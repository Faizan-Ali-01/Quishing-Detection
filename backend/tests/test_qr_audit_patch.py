"""Regression tests with controlled weights; not real checkpoint accuracy tests."""
import csv
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import torch
import qrcode
from PIL import Image
from torchvision.models import mobilenet_v3_small
from app.config import QrModelSettings, load_settings
from app.predictors.base import ModelNotAvailable
from app.predictors.qr_model import TorchQrModel, prepare_image
from scripts.evaluate_qr_accuracy import metrics, choose_threshold, read_manifest
from scripts.fix_qr_notebook import patch_notebook

torch.set_num_threads(1)

@pytest.fixture(scope="module")
def weights(tmp_path_factory):
    p = tmp_path_factory.mktemp("qr")
    m = mobilenet_v3_small(weights=None, num_classes=2).eval()
    with torch.no_grad():
        for param in m.parameters():
            param.zero_()
        m.classifier[3].bias.copy_(torch.tensor([-2., 2.]))
    torch.save(m.state_dict(), p / "model.pt")
    torch.save({"model_state_dict": m.state_dict()}, p / "wrapped.pt")
    return p


def qr_image():
    return qrcode.make("https://example.com").convert("RGB")


def test_independent_class_indexes(weights):
    qr = TorchQrModel(weights, QrModelSettings())
    reversed_fixture = TorchQrModel(weights, QrModelSettings(malicious_index=0))
    assert qr.predict(qr_image()).prediction == "malicious"
    assert reversed_fixture.predict(qr_image()).prediction == "benign"
    assert qr.malicious_probability(qr_image()) == pytest.approx(.9820138)


def test_rgb_matches_legacy_exactly(weights):
    qr = TorchQrModel(weights, QrModelSettings())
    image = qr_image()
    assert torch.equal(qr._transform(prepare_image(image, "legacy")), qr._transform(prepare_image(image, "raw")))
    assert qr.malicious_probability(image, mode="legacy") == qr.malicious_probability(image, mode="raw")


def test_transparent_qr_composites_white():
    rgb = np.asarray(qr_image())
    arr = np.zeros((*rgb.shape[:2], 4), dtype=np.uint8)
    arr[..., 3] = np.where(rgb[..., 0] == 0, 255, 0)
    transparent = Image.fromarray(arr)
    assert np.array_equal(np.asarray(prepare_image(transparent)), rgb)
    assert not np.array_equal(np.asarray(prepare_image(transparent, "legacy")), rgb)


def test_rectification_preserves_payload_on_padded_image():
    import cv2
    img = qr_image()
    canvas = Image.new("RGB", (900, 600), "white")
    canvas.paste(img, (400, 100))
    rect = prepare_image(canvas, "rectified")
    assert rect.size == (224, 224)
    assert cv2.QRCodeDetector().detectAndDecode(np.asarray(rect))[0] == "https://example.com"


def test_rectification_no_detection_falls_back():
    img = Image.new("RGB", (80, 40), "white")
    assert np.array_equal(np.asarray(prepare_image(img, "rectified")), np.asarray(img))


def test_checkpoint_wrapper_loads(weights):
    m = TorchQrModel(weights, QrModelSettings(file="wrapped.pt"))
    assert m.predict(qr_image()).prediction == "malicious"


def test_metadata_mapping_mismatch_rejected(weights, tmp_path):
    import shutil
    shutil.copyfile(weights / "model.pt", tmp_path / "model.pt")
    (tmp_path / "model_metadata.json").write_text(json.dumps({"num_classes":2,"image_size":224,"mean":[.485,.456,.406],"std":[.229,.224,.225],"input_format":"RGB","class_mapping":{"0":"Benign","1":"Malicious"}}))
    with pytest.raises(ModelNotAvailable, match="class mapping"):
        TorchQrModel(tmp_path, QrModelSettings(malicious_index=0))
    assert TorchQrModel(tmp_path, QrModelSettings()).predict(qr_image()).prediction == "malicious"


@pytest.mark.parametrize("bad", [float("nan"), -0.1, 1.1])
def test_bad_threshold_rejected(weights, bad):
    with pytest.raises(ModelNotAvailable, match="threshold"):
        TorchQrModel(weights, QrModelSettings(threshold=bad))


class Broken(torch.nn.Module):
    def forward(self, x):
        return torch.full((1, 2), float("nan"))


def test_nonfinite_torchscript_rejected(tmp_path):
    torch.jit.trace(Broken(), torch.zeros(1,3,224,224)).save(str(tmp_path / "model.pt"))
    with pytest.raises(ModelNotAvailable, match="non-finite"):
        TorchQrModel(tmp_path, QrModelSettings())


class WrongShape(torch.nn.Module):
    def forward(self, x):
        return torch.zeros(1, 3)


def test_wrong_shape_torchscript_rejected(tmp_path):
    torch.jit.trace(WrongShape(), torch.zeros(1,3,224,224)).save(str(tmp_path / "model.pt"))
    with pytest.raises(ModelNotAvailable, match="logits shape"):
        TorchQrModel(tmp_path, QrModelSettings())


def test_single_logit_compatibility(tmp_path):
    m = mobilenet_v3_small(weights=None, num_classes=1).eval()
    torch.save(m.state_dict(), tmp_path / "model.pt")
    p = TorchQrModel(tmp_path, QrModelSettings(num_outputs=1)).malicious_probability(qr_image())
    assert 0 <= p <= 1


def test_url_config_still_independent(tmp_path, monkeypatch):
    (tmp_path / "config.json").write_text(json.dumps({"qr":{"malicious_index":1,"preprocessing":"rectified"},"url":{"malicious_index":0,"max_length":64,"runtime":"onnx"}}))
    monkeypatch.setenv("QD_MODELS_DIR", str(tmp_path))
    s = load_settings()
    assert s.qr.malicious_index == 1 and s.url.malicious_index == 0
    assert s.qr.preprocessing == "rectified" and s.url.max_length == 64


def test_metrics_and_threshold():
    m = metrics([0,0,1,1], [.1,.9,.8,.2], .5)
    assert (m["tn"],m["fp"],m["tp"],m["fn"]) == (1,1,1,1)
    t, m = choose_threshold(np.array([0,0,1,1]), np.array([.1,.2,.3,.4]), 1)
    assert m["recall"] == m["specificity"] == 1 and .2 < t <= .3


def test_group_leakage_rejected(tmp_path):
    for i in range(2):
        Image.new("RGB", (20+i,20), "white").save(tmp_path / f"{i}.png")
    p = tmp_path / "m.csv"
    p.write_text("path,label,split,group\n0.png,benign,validation,same\n1.png,malicious,test,same\n")
    with pytest.raises(ValueError, match="Group leakage"):
        read_manifest(p)


def test_notebook_patch_is_idempotent(tmp_path):
    p = tmp_path / "train.ipynb"
    source = """def run_stage(stage, max_epochs):
    for epoch in range(start_epoch, max_epochs + 1):
        if improved:
            best_val_loss = val_loss
            patience_counter = 0

            # Best model weights are saved separately from the resumable state.
            atomic_save_to_drive(model.state_dict(), BEST_MODEL_PATH)
            print("New best validation loss — best_model.pth updated.")
        else:
            patience_counter += 1
"""
    p.write_text(json.dumps({"cells":[{"cell_type":"code","source":source.splitlines(True)}]}))
    assert patch_notebook(p) is True
    assert "GLOBAL_BEST_CHECKPOINT_FIX" in p.read_text()
    assert patch_notebook(p) is False
    assert p.with_suffix(".ipynb.bak").exists()


def test_decoder_accepts_transparent_and_plain_qr():
    from app.qr_decode import decode_qr_text, has_qr_code, as_web_link
    rgb = np.asarray(qr_image())
    arr = np.zeros((*rgb.shape[:2], 4), dtype=np.uint8)
    arr[..., 3] = np.where(rgb[..., 0] == 0, 255, 0)
    for im in (qr_image(), Image.fromarray(arr)):
        assert has_qr_code(im)
        assert as_web_link(decode_qr_text(im)) == "https://example.com"
    assert as_web_link("WIFI:S:test;") is None
    assert not has_qr_code(Image.new("RGB", (80,80), "white"))


def test_exif_orientation():
    img = Image.new("RGB", (10,20), "white")
    img.getexif()[274] = 6
    assert prepare_image(img).size == (20,10)
    assert prepare_image(img, "legacy").size == (10,20)


def test_manifest_valid_and_duplicates_rejected(tmp_path):
    for i in range(4):
        Image.new("RGB", (20+i,20), "white").save(tmp_path / f"{i}.png")
    p = tmp_path / "manifest.csv"
    p.write_text("path,label,split,group\n0.png,benign,validation,a\n1.png,malicious,validation,b\n2.png,benign,test,c\n3.png,malicious,test,d\n")
    assert len(read_manifest(p)) == 4
    with p.open("a") as f:
        f.write("0.png,benign,validation,a\n")
    with pytest.raises(ValueError, match="Duplicate image"):
        read_manifest(p)

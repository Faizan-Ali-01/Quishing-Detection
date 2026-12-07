"""Checks that the real loading code works, using tiny random models built on the fly in a temp folder.
These are test fixtures only: they say nothing about real model quality. Skipped if PyTorch is not installed."""

import json

import pytest
from PIL import Image

torch = pytest.importorskip("torch")
pytest.importorskip("torchvision")
transformers = pytest.importorskip("transformers")

from torchvision.models import mobilenet_v3_small  # noqa: E402

from app.config import QrModelSettings, Settings, UrlModelSettings  # noqa: E402
from app.main import create_app, load_predictors  # noqa: E402
from app.predictors.base import ModelNotAvailable, to_verdict  # noqa: E402
from app.predictors.qr_model import TorchQrModel  # noqa: E402
from app.predictors.url_model import TransformersUrlModel  # noqa: E402

IMG = Image.new("RGB", (64, 64), "white")


def test_to_verdict_threshold_and_confidence():
    v = to_verdict(0.8, 0.5, "m")
    assert (v.prediction, round(v.confidence, 2)) == ("malicious", 0.8)
    v = to_verdict(0.2, 0.5, "m")
    assert (v.prediction, round(v.confidence, 2)) == ("benign", 0.8)
    assert to_verdict(0.5, 0.5, "m").prediction == "malicious"  # threshold is inclusive


# ---------- QR model ----------
def test_qr_missing_file_is_a_clear_error(tmp_path):
    with pytest.raises(ModelNotAvailable, match="not found"):
        TorchQrModel(tmp_path, QrModelSettings())


def test_qr_loads_a_state_dict(tmp_path):
    torch.save(mobilenet_v3_small(weights=None, num_classes=2).state_dict(), tmp_path / "model.pt")
    v = TorchQrModel(tmp_path, QrModelSettings()).predict(IMG)
    assert v.prediction in ("benign", "malicious") and 0.0 <= v.confidence <= 1.0
    assert v.model == "mobilenetv3-small"


def test_qr_loads_a_single_logit_model(tmp_path):
    torch.save(mobilenet_v3_small(weights=None, num_classes=1).state_dict(), tmp_path / "model.pt")
    v = TorchQrModel(tmp_path, QrModelSettings(num_outputs=1)).predict(IMG)
    assert 0.0 <= v.confidence <= 1.0


def test_qr_loads_torchscript(tmp_path):
    scripted = torch.jit.script(mobilenet_v3_small(weights=None, num_classes=2).eval())
    scripted.save(str(tmp_path / "model.pt"))
    assert TorchQrModel(tmp_path, QrModelSettings()).predict(IMG).model == "mobilenetv3-small"


def test_qr_wrong_head_gives_a_helpful_error(tmp_path):
    torch.save(mobilenet_v3_small(weights=None, num_classes=5).state_dict(), tmp_path / "model.pt")
    with pytest.raises(ModelNotAvailable, match="num_outputs"):
        TorchQrModel(tmp_path, QrModelSettings())


def test_qr_refuses_a_pickled_full_model(tmp_path):
    torch.save(mobilenet_v3_small(weights=None, num_classes=2), tmp_path / "model.pt")  # whole object, not weights
    with pytest.raises(ModelNotAvailable):
        TorchQrModel(tmp_path, QrModelSettings())


def test_qr_malicious_index_flips_the_verdict(tmp_path):
    # A random model gives ~0.5 for both classes, which cannot show a flip. Bias the head so class 1 clearly wins.
    model = mobilenet_v3_small(weights=None, num_classes=2)
    with torch.no_grad():
        model.classifier[3].bias.copy_(torch.tensor([0.0, 4.0]))
    torch.save(model.state_dict(), tmp_path / "model.pt")
    a = TorchQrModel(tmp_path, QrModelSettings(malicious_index=1)).predict(IMG)
    b = TorchQrModel(tmp_path, QrModelSettings(malicious_index=0)).predict(IMG)
    assert (a.prediction, b.prediction) == ("malicious", "benign")


# ---------- URL model ----------
def make_tiny_url_model(directory):
    tokens = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "http", "##s", ":", "/", ".", "com", "example"]
    (directory / "vocab.txt").write_text("\n".join(tokens), encoding="utf-8")
    tok = transformers.BertTokenizer(str(directory / "vocab.txt"))
    cfg = transformers.BertConfig(
        vocab_size=len(tokens), hidden_size=16, num_hidden_layers=1, num_attention_heads=2,
        intermediate_size=32, max_position_embeddings=64, num_labels=2,
    )
    transformers.BertForSequenceClassification(cfg).save_pretrained(directory)
    tok.save_pretrained(directory)


def test_url_missing_folder_is_a_clear_error(tmp_path):
    with pytest.raises(ModelNotAvailable, match="not found"):
        TransformersUrlModel(tmp_path, UrlModelSettings())


def test_url_loads_a_saved_model_and_predicts(tmp_path):
    make_tiny_url_model(tmp_path)
    m = TransformersUrlModel(tmp_path, UrlModelSettings(name="urlbert-tiny-v6", head_directory=""))
    v = m.predict("https://example.com/" + "a" * 5000)  # very long input is truncated, not an error
    assert v.prediction in ("benign", "malicious") and 0.0 <= v.confidence <= 1.0
    assert v.model == "urlbert-tiny-v6"


# ---------- whole app with real loaders ----------
def test_app_loads_models_from_the_folder_and_serves_them(tmp_path):
    from fastapi.testclient import TestClient

    (tmp_path / "qr").mkdir()
    (tmp_path / "url").mkdir()
    torch.save(mobilenet_v3_small(weights=None, num_classes=2).state_dict(), tmp_path / "qr" / "model.pt")
    make_tiny_url_model(tmp_path / "url")
    (tmp_path / "config.json").write_text(
        json.dumps({"url": {"name": "my-url-model", "head_directory": ""}}), encoding="utf-8"
    )

    from app.config import load_settings
    import os
    os.environ["QD_MODELS_DIR"] = str(tmp_path)
    try:
        settings = load_settings()
    finally:
        del os.environ["QD_MODELS_DIR"]
    qr, url, problems = load_predictors(settings)
    assert problems == {}

    with TestClient(create_app(Settings(models_dir=tmp_path), qr=qr, url=url)) as c:
        r = c.post("/api/analyze/url", json={"url": "https://example.com"})
    assert r.status_code == 200 and r.json()["model"] == "my-url-model"

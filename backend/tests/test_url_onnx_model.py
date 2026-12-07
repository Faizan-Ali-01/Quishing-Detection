"""Unit tests for URLBERT's ONNX + tokenizer deployment package."""

import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from app.config import UrlModelSettings
from app.predictors.base import ModelNotAvailable
from app.predictors.url_model import OnnxUrlModel


class FakeEncoding:
    ids = [1, 10, 2, 0]
    attention_mask = [1, 1, 1, 0]


class FakeTokenizer:
    def __init__(self):
        self.truncation = None
        self.padding = None

    @classmethod
    def from_file(cls, path):
        return cls()

    def token_to_id(self, token):
        return 0 if token == "[PAD]" else 1

    def enable_truncation(self, **kwargs):
        self.truncation = kwargs

    def enable_padding(self, **kwargs):
        self.padding = kwargs

    def encode(self, text):
        return FakeEncoding()


class FakeSession:
    def __init__(self, model_path, providers):
        assert providers == ["CPUExecutionProvider"]
        self.seen = None

    def get_inputs(self):
        return [types.SimpleNamespace(name="input_ids"), types.SimpleNamespace(name="attention_mask")]

    def get_outputs(self):
        return [types.SimpleNamespace(name="logits")]

    def run(self, outputs, feeds):
        self.seen = (outputs, feeds)
        return [np.asarray([[4.0, 0.0]], dtype=np.float32)]


def make_package(tmp_path: Path):
    (tmp_path / "tokenizer").mkdir()
    (tmp_path / "urlbert_model.onnx").write_bytes(b"fake-onnx")
    (tmp_path / "tokenizer" / "tokenizer.json").write_text("{}", encoding="utf-8")
    (tmp_path / "tokenizer" / "tokenizer_config.json").write_text(
        json.dumps({"pad_token": "[PAD]", "pad_token_type_id": 0}), encoding="utf-8"
    )
    (tmp_path / "model_info.json").write_text(
        json.dumps({
            "model_file": "urlbert_model.onnx",
            "tokenizer_directory": "tokenizer",
            "max_sequence_length": 64,
            "input_names": ["input_ids", "attention_mask"],
            "output_names": ["logits"],
            "phishing_probability_index": 0,
        }),
        encoding="utf-8",
    )


def install_fake_runtime(monkeypatch):
    fake_tokenizers = types.ModuleType("tokenizers")
    fake_tokenizers.Tokenizer = FakeTokenizer
    fake_ort = types.ModuleType("onnxruntime")
    fake_ort.InferenceSession = FakeSession
    monkeypatch.setitem(sys.modules, "tokenizers", fake_tokenizers)
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_ort)


def test_onnx_url_model_uses_phishing_class_zero(tmp_path, monkeypatch):
    make_package(tmp_path)
    install_fake_runtime(monkeypatch)

    model = OnnxUrlModel(
        tmp_path, UrlModelSettings(name="urlbert-tiny-v6", runtime="onnx", max_length=64, malicious_index=0)
    )
    verdict = model.predict("https://example.test/login")

    assert verdict.prediction == "malicious"
    assert verdict.model == "urlbert-tiny-v6"
    assert 0.9 < verdict.confidence < 1.0


def test_onnx_url_model_rejects_sequence_length_mismatch(tmp_path, monkeypatch):
    make_package(tmp_path)
    install_fake_runtime(monkeypatch)

    with pytest.raises(ModelNotAvailable, match="max_length mismatch"):
        OnnxUrlModel(
            tmp_path, UrlModelSettings(name="urlbert-tiny-v6", runtime="onnx", max_length=128, malicious_index=0)
        )


def test_onnx_url_model_rejects_class_mapping_mismatch(tmp_path, monkeypatch):
    make_package(tmp_path)
    install_fake_runtime(monkeypatch)

    with pytest.raises(ModelNotAvailable, match="class mapping mismatch"):
        OnnxUrlModel(
            tmp_path, UrlModelSettings(name="urlbert-tiny-v6", runtime="onnx", max_length=64, malicious_index=1)
        )


def test_onnx_url_model_requires_complete_package(tmp_path):
    with pytest.raises(ModelNotAvailable, match="metadata not found"):
        OnnxUrlModel(
            tmp_path, UrlModelSettings(name="urlbert-tiny-v6", runtime="onnx", max_length=64, malicious_index=0)
        )


def test_load_predictors_uses_configured_onnx_runtime(tmp_path, monkeypatch):
    from app.config import Settings
    from app.main import load_predictors

    class FakeOnnxUrlModel:
        name = "fake-onnx"

        def __init__(self, directory, settings):
            self.directory = directory
            self.settings = settings

    monkeypatch.setattr("app.predictors.url_model.OnnxUrlModel", FakeOnnxUrlModel)

    _, url_model, problems = load_predictors(
        Settings(models_dir=tmp_path, url=UrlModelSettings(runtime="onnx", max_length=64, malicious_index=0))
    )

    assert isinstance(url_model, FakeOnnxUrlModel)
    assert "url" not in problems


def test_real_urlbert_package_smoke():
    """Run against the checked-in ONNX artifact when inference dependencies are installed."""
    pytest.importorskip("onnxruntime")
    pytest.importorskip("tokenizers")
    repo_root = Path(__file__).resolve().parents[1]
    package = repo_root / "models" / "url"
    model = OnnxUrlModel(
        package, UrlModelSettings(name="urlbert-tiny-v6", runtime="onnx", max_length=64, malicious_index=0)
    )
    verdict = model.predict("https://example.com/account/login")
    assert verdict.prediction in ("benign", "malicious")
    assert 0.0 <= verdict.confidence <= 1.0
    assert verdict.model == "urlbert-tiny-v6"

import json
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("transformers")
pytest.importorskip("safetensors")

from fastapi.testclient import TestClient  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.predictors.url_model import TransformersUrlModel  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BACKEND_DIR / "models"
URL_DIR = MODEL_DIR / "url"
HEAD_DIR = URL_DIR / "heads" / "phishbd_2026"
MODEL_PATH = HEAD_DIR / "model.safetensors"

pytestmark = pytest.mark.skipif(not MODEL_PATH.is_file(), reason="real URL model weights are not present")


def test_real_url_model_loads_and_predicts():
    settings = load_settings()
    model = TransformersUrlModel(settings.url_dir, settings.url)

    verdict = model.predict("https://example.com/account/login")

    assert verdict.prediction in ("benign", "malicious")
    assert 0.0 <= verdict.confidence <= 1.0
    assert verdict.model == "urlbert-tiny-v6-phishbd-2026"


def test_url_config_matches_model_head_labels():
    settings = load_settings()
    head_config = json.loads((HEAD_DIR / "config.json").read_text(encoding="utf-8"))
    encoder_config = json.loads((URL_DIR / "config.json").read_text(encoding="utf-8"))

    assert settings.url.head_directory == "heads/phishbd_2026"
    assert settings.url.max_length == head_config["max_length"] == 256
    assert settings.url.malicious_index == 1
    assert head_config["id2label"]["1"] == "phishing"
    assert encoder_config["vocab_size"] == 8193
    assert encoder_config["bos_token_id"] == 1
    assert encoder_config["eos_token_id"] == 2


def test_health_reports_real_models_as_loaded():
    with TestClient(create_app(load_settings())) as client:
        body = client.get("/api/health").json()
        response = client.post("/api/analyze/url", json={"url": "https://example.com"})
        verdict = response.json()

    assert body["qr"]["loaded"] is True
    assert body["qr"]["problem"] is None
    assert body["url"]["loaded"] is True
    assert body["url"]["problem"] is None
    assert response.status_code == 200
    assert verdict["model"] == "urlbert-tiny-v6-phishbd-2026"
    assert verdict["prediction"] in ("benign", "malicious")
    assert 0.0 <= verdict["confidence"] <= 1.0

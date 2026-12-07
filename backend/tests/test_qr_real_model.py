import json
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("torchvision")
qrcode = pytest.importorskip("qrcode")

from fastapi.testclient import TestClient  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.predictors.qr_model import TorchQrModel  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BACKEND_DIR / "models"
MODEL_PATH = MODEL_DIR / "qr" / "model.pt"

pytestmark = pytest.mark.skipif(not MODEL_PATH.is_file(), reason="real QR model weights are not present")


def test_real_qr_model_loads():
    settings = load_settings()
    model = TorchQrModel(settings.qr_dir, settings.qr)
    assert model.name == settings.qr.name


def test_real_qr_model_predicts_generated_qr():
    settings = load_settings()
    model = TorchQrModel(settings.qr_dir, settings.qr)
    image = qrcode.make("https://example.com/qr-model-test").convert("RGB")

    verdict = model.predict(image)

    assert verdict.prediction in ("benign", "malicious")
    assert 0.0 <= verdict.confidence <= 1.0
    assert verdict.model == settings.qr.name


def test_qr_config_matches_model_metadata():
    settings = load_settings()
    metadata = json.loads((MODEL_PATH.parent / "model_metadata.json").read_text(encoding="utf-8"))

    assert settings.qr.image_size == metadata["image_size"]
    assert settings.qr.mean == tuple(metadata["mean"])
    assert settings.qr.std == tuple(metadata["std"])
    assert settings.qr.num_outputs == metadata["num_classes"] == 2
    assert settings.qr.malicious_index == 1
    assert settings.qr.threshold == 0.5


def test_health_reports_real_qr_model_as_loaded():
    with TestClient(create_app(load_settings())) as client:
        body = client.get("/api/health").json()

    assert body["qr"]["loaded"] is True
    assert body["qr"]["problem"] is None
    assert body["url"]["loaded"] is True
    assert body["url"]["problem"] is None

"""API tests with stand-in predictors. They test the web layer (validation, errors, QR decoding, response shapes),
not the real models: those are checked in test_loaders.py once PyTorch is installed."""

import io

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import MAX_IMAGE_BYTES, Settings
from app.main import create_app
from app.predictors import Verdict


class FakeUrl:
    name = "fake-url"

    def __init__(self):
        self.seen: list[str] = []

    def predict(self, url):
        self.seen.append(url)
        return Verdict("malicious", 0.9, self.name)


class FakeQr:
    name = "fake-qr"

    def __init__(self):
        self.calls = 0

    def predict(self, image):
        self.calls += 1
        assert isinstance(image, Image.Image)
        return Verdict("benign", 0.8, self.name)


def client(qr=None, url=None):
    return TestClient(create_app(Settings(), qr=qr, url=url))


def qr_png(text: str) -> bytes:
    encoder = cv2.QRCodeEncoder.create()
    bitmap = encoder.encode(text)
    big = cv2.resize(bitmap, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    big = cv2.copyMakeBorder(big, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
    ok, buf = cv2.imencode(".png", big)
    assert ok
    return buf.tobytes()


def image_bytes(fmt: str, size=(40, 40)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, "white").save(out, format=fmt)
    return out.getvalue()


def post_image(c, data: bytes, name="x.png", content_type="image/png"):
    return c.post("/api/analyze/qr", files={"image": (name, data, content_type)})


# ---------- health ----------
def test_health_reports_which_models_are_loaded():
    with client(qr=FakeQr()) as c:
        body = c.get("/api/health").json()
    assert body["qr"]["loaded"] is True and body["qr"]["name"] == "fake-qr"
    assert body["url"]["loaded"] is False


# ---------- /analyze/url ----------
def test_url_returns_the_contract_shape():
    fake = FakeUrl()
    with client(url=fake) as c:
        r = c.post("/api/analyze/url", json={"url": "  https://example.com/login  "})
    assert r.status_code == 200
    assert r.json() == {"prediction": "malicious", "confidence": 0.9, "model": "fake-url"}
    assert fake.seen == ["https://example.com/login"]  # trimmed, and the model got the text only


@pytest.mark.parametrize("bad", ["", "   ", "javascript:alert(1)", "ftp://example.com", "https://exa mple.com", "x" * 3000])
def test_url_rejects_bad_input(bad):
    with client(url=FakeUrl()) as c:
        r = c.post("/api/analyze/url", json={"url": bad})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "INVALID_INPUT"


def test_url_missing_body_is_a_400_not_a_422():
    with client(url=FakeUrl()) as c:
        r = c.post("/api/analyze/url", json={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_INPUT"


def test_url_503_when_model_not_loaded():
    with client(qr=FakeQr()) as c:  # no url model
        r = c.post("/api/analyze/url", json={"url": "https://example.com"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "MODEL_UNAVAILABLE"


# ---------- /analyze/qr ----------
def test_qr_decodes_link_and_runs_both_models():
    fake_url = FakeUrl()
    with client(qr=FakeQr(), url=fake_url) as c:
        r = post_image(c, qr_png("https://example.com/pay?id=1"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["qr"] == {"prediction": "benign", "confidence": 0.8, "model": "fake-qr"}
    assert body["decoded_url"] == "https://example.com/pay?id=1"
    assert body["url"]["prediction"] == "malicious"
    assert fake_url.seen == ["https://example.com/pay?id=1"]


def test_qr_with_non_link_text_is_not_sent_to_the_url_model():
    fake_url = FakeUrl()
    with client(qr=FakeQr(), url=fake_url) as c:
        body = post_image(c, qr_png("WIFI:S:home;T:WPA;P:secret;;")).json()
    assert body["decoded_url"] is None and body["url"] is None
    assert body["qr"]["prediction"] == "benign"
    assert fake_url.seen == []


def test_image_without_qr_is_rejected_before_model_inference():
    fake_qr = FakeQr()
    with client(qr=fake_qr, url=FakeUrl()) as c:
        r = post_image(c, image_bytes("PNG", (200, 200)))
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "QR_NOT_FOUND"
    assert fake_qr.calls == 0


def test_image_without_qr_is_rejected_even_when_qr_model_is_unavailable():
    with client(url=FakeUrl()) as c:
        r = post_image(c, image_bytes("PNG"))
    assert r.status_code == 422 and r.json()["error"]["code"] == "QR_NOT_FOUND"


def test_qr_503_when_image_model_not_loaded():
    with client(url=FakeUrl()) as c:
        r = post_image(c, qr_png("https://example.com"))
    assert r.status_code == 503 and r.json()["error"]["code"] == "MODEL_UNAVAILABLE"


@pytest.mark.parametrize("fmt,mime", [("JPEG", "image/jpeg"), ("WEBP", "image/webp")])
def test_qr_accepts_jpeg_and_webp(fmt, mime):
    out = io.BytesIO()
    Image.open(io.BytesIO(qr_png("https://example.com"))).convert("RGB").save(out, format=fmt)
    with client(qr=FakeQr(), url=FakeUrl()) as c:
        r = post_image(c, out.getvalue(), "x", mime)
    assert r.status_code == 200, r.text


def test_qr_checks_content_not_the_declared_type():
    with client(qr=FakeQr()) as c:
        r = post_image(c, b"<svg xmlns='http://www.w3.org/2000/svg'/>", "evil.png", "image/png")
    assert r.status_code == 415 and r.json()["error"]["code"] == "UNSUPPORTED_FILE"


def test_qr_rejects_gif():
    with client(qr=FakeQr()) as c:
        r = post_image(c, image_bytes("GIF"), "x.gif", "image/gif")
    assert r.status_code == 415


def test_qr_rejects_empty_and_oversize():
    with client(qr=FakeQr()) as c:
        assert post_image(c, b"").status_code == 400
        r = post_image(c, b"0" * (MAX_IMAGE_BYTES + 10))
    assert r.status_code == 413 and r.json()["error"]["code"] == "UNSUPPORTED_FILE"


def test_qr_missing_file_field_is_400():
    with client(qr=FakeQr()) as c:
        r = c.post("/api/analyze/qr")
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_INPUT"


def test_unexpected_error_is_a_clean_500_without_details():
    class Boom(FakeUrl):
        def predict(self, url):
            raise RuntimeError("secret internals")

    with TestClient(create_app(Settings(), url=Boom()), raise_server_exceptions=False) as c:
        r = c.post("/api/analyze/url", json={"url": "https://example.com"})
    assert r.status_code == 500
    assert r.json() == {"error": {"code": "INTERNAL", "message": "Something went wrong on the server."}}
    assert "secret" not in r.text


def test_numpy_is_importable():  # guards the cv2/numpy pairing used by qr_decode
    assert np.zeros(1).size == 1

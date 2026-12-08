"""Quishing detection API. Stateless: nothing is stored, no input is logged, no submitted URL is ever fetched."""

from __future__ import annotations

import io
import logging
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel

from .config import MAX_IMAGE_BYTES, MAX_IMAGE_PIXELS, MAX_URL_LENGTH, Settings, load_settings
from .predictors import ModelNotAvailable, QrPredictor, UrlPredictor, Verdict
from .qr_decode import as_web_link, decode_qr_text, has_qr_code

log = logging.getLogger("quishing")

ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


class UrlRequest(BaseModel):
    url: str


def verdict_json(v: Verdict) -> dict:
    return {"prediction": v.prediction, "confidence": round(v.confidence, 6), "model": v.model}


_CONTROL_OR_SPACE = re.compile(r"[\s\x00-\x1f]")
_SCHEME = re.compile(r"^([a-z][a-z0-9+.-]*)://", re.I)


def check_url(raw: str) -> str:
    """Validate the URL text. The server never opens it; this only guards the model input."""
    url = raw.strip()
    if not url:
        raise ApiError(400, "INVALID_INPUT", "Enter a URL to check.")
    if len(url) > MAX_URL_LENGTH:
        raise ApiError(400, "INVALID_INPUT", f"This URL is longer than {MAX_URL_LENGTH} characters.")
    if _CONTROL_OR_SPACE.search(url):
        raise ApiError(400, "INVALID_INPUT", "A URL cannot contain spaces or line breaks.")
    m = _SCHEME.match(url)
    if (m and m.group(1).lower() not in ("http", "https")) or re.match(r"^(javascript|data|file|vbscript|blob):", url, re.I):
        raise ApiError(400, "INVALID_INPUT", "Only http and https links can be checked.")
    return url


def open_image(data: bytes) -> Image.Image:
    """Check the bytes really are a PNG/JPEG/WebP of sane size (by content, not by file name) and decode it."""
    if not data:
        raise ApiError(400, "UNSUPPORTED_FILE", "This file is empty.")
    if len(data) > MAX_IMAGE_BYTES:
        raise ApiError(413, "UNSUPPORTED_FILE", f"The image is larger than {MAX_IMAGE_BYTES // 1024 // 1024} MB.")
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ALLOWED_FORMATS:
            raise ApiError(415, "UNSUPPORTED_FILE", "Use a PNG, JPEG, or WebP image.")
        if img.width * img.height > MAX_IMAGE_PIXELS:
            raise ApiError(413, "UNSUPPORTED_FILE", "The image has too many pixels.")
        img.load()
        return img
    except ApiError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise ApiError(415, "UNSUPPORTED_FILE", "This file is not a readable PNG, JPEG, or WebP image.") from None


def load_predictors(settings: Settings) -> tuple[QrPredictor | None, UrlPredictor | None, dict[str, str]]:
    """Load each model independently so one missing model does not stop the other. Returns the reasons for any failure."""
    from .predictors.qr_model import TorchQrModel
    from .predictors.url_model import OnnxUrlModel, TransformersUrlModel

    problems: dict[str, str] = {}
    qr = url = None
    try:
        qr = TorchQrModel(settings.qr_dir, settings.qr)
    except ModelNotAvailable as e:
        problems["qr"] = str(e)
    try:
        if settings.url.runtime == "transformers":
            url = TransformersUrlModel(settings.url_dir, settings.url)
        elif settings.url.runtime == "onnx":
            url = OnnxUrlModel(settings.url_dir, settings.url)
        else:
            raise ModelNotAvailable(f"Unsupported URL model runtime: {settings.url.runtime}.")
    except ModelNotAvailable as e:
        problems["url"] = str(e)
    return qr, url, problems


def create_app(
    settings: Settings | None = None,
    qr: QrPredictor | None = None,
    url: UrlPredictor | None = None,
) -> FastAPI:
    """Pass `qr`/`url` to inject predictors (used by tests). Otherwise models are loaded from settings.models_dir at startup."""
    settings = settings or load_settings()
    inject = qr is not None or url is not None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if inject:
            app.state.qr, app.state.url, app.state.problems = qr, url, {}
        else:
            app.state.qr, app.state.url, app.state.problems = load_predictors(settings)
        for which, why in app.state.problems.items():
            log.warning("%s model not loaded: %s", which, why)
        yield

    app = FastAPI(title="Quishing Detection API", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json")

    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["POST", "GET"], allow_headers=["Content-Type"])

    @app.exception_handler(ApiError)
    async def _api_error(_: Request, e: ApiError):
        return JSONResponse({"error": {"code": e.code, "message": e.message}}, status_code=e.status)

    @app.exception_handler(RequestValidationError)
    async def _bad_request(_: Request, __: RequestValidationError):
        return JSONResponse({"error": {"code": "INVALID_INPUT", "message": "The request was malformed."}}, status_code=400)

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, e: Exception):
        log.exception("unexpected error: %s", type(e).__name__)  # type only; never the input
        return JSONResponse({"error": {"code": "INTERNAL", "message": "Something went wrong on the server."}}, status_code=500)

    def need(app_: FastAPI, which: str, label: str):
        model = getattr(app_.state, which)
        if model is None:
            why = app_.state.problems.get(which, f"The {label} model is not loaded.")
            raise ApiError(503, "MODEL_UNAVAILABLE", why)
        return model

    @app.get("/api/health")
    def health(request: Request):
        s = request.app.state
        return {
            "qr": {"loaded": s.qr is not None, "name": getattr(s.qr, "name", None), "problem": s.problems.get("qr")},
            "url": {"loaded": s.url is not None, "name": getattr(s.url, "name", None), "problem": s.problems.get("url")},
        }

    # Plain `def` handlers: FastAPI runs them in a worker thread, so model inference does not block other requests.
    @app.post("/api/analyze/url")
    def analyze_url(body: UrlRequest, request: Request):
        text = check_url(body.url)
        model = need(request.app, "url", "URL")
        return verdict_json(model.predict(text))

    @app.post("/api/analyze/qr")
    def analyze_qr(request: Request, image: UploadFile = File(...)):
        """Visual QR classification does not replace decoding and checking the encoded URL."""
        data = image.file.read(MAX_IMAGE_BYTES + 1)
        img = open_image(data)
        if not has_qr_code(img):
            raise ApiError(422, "QR_NOT_FOUND", "No QR code was detected in this image.")
        qr_model = need(request.app, "qr", "QR image")
        qr_verdict = qr_model.predict(img)

        link = as_web_link(decode_qr_text(img) or "")
        url_verdict = None
        if link is not None and request.app.state.url is not None:
            url_verdict = request.app.state.url.predict(link)
        return {
            "qr": verdict_json(qr_verdict),
            "decoded_url": link,
            "url": verdict_json(url_verdict) if url_verdict else None,
        }

    return app


app = create_app()

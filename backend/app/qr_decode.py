"""Decode a QR code from an image and keep it only if it is a web link."""
from __future__ import annotations

import re
import cv2
import numpy as np
from PIL import Image
from .predictors.qr_model import prepare_image

_SCHEME = re.compile(r"^([a-z][a-z0-9+.-]*)://", re.I)
_HOST_LIKE = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+(:\d+)?([/?#]\S*)?$", re.I)


def as_web_link(text: str) -> str | None:
    text = text.strip()
    if not text:
        return None
    m = _SCHEME.match(text)
    if m:
        return text if m.group(1).lower() in ("http", "https") else None
    return text if _HOST_LIKE.match(text) else None


def _candidates(image: Image.Image):
    # Same white-background and EXIF correction as QR inference. No URL/model use.
    rgb = np.asarray(prepare_image(image, "raw"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    yield bgr
    # Preserve the existing 2x fallback, but allocate it only if needed.
    yield cv2.resize(bgr, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)


def decode_qr_text(image: Image.Image) -> str | None:
    detector = cv2.QRCodeDetector()
    for candidate in _candidates(image):
        try:
            text, _, _ = detector.detectAndDecode(candidate)
        except (cv2.error, UnicodeDecodeError):
            continue
        if text:
            return text
    return None


def has_qr_code(image: Image.Image) -> bool:
    detector = cv2.QRCodeDetector()
    for candidate in _candidates(image):
        try:
            detected, points = detector.detect(candidate)
        except cv2.error:
            continue
        if detected and points is not None:
            return True
    return False

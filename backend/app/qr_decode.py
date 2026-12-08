"""Decode a QR code from an image and keep it only if it is a web link."""

from __future__ import annotations

import re

import cv2
import numpy as np
from PIL import Image

_SCHEME = re.compile(r"^([a-z][a-z0-9+.-]*)://", re.I)
# A bare "example.com/path" is common in phishing QR codes, so accept host-like text without a scheme.
_HOST_LIKE = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+(:\d+)?([/?#]\S*)?$", re.I)


def as_web_link(text: str) -> str | None:
    """Return the text if it is an http(s) link or a scheme-less host, else None (mailto:, WIFI:, plain text...)."""
    text = text.strip()
    if not text:
        return None
    m = _SCHEME.match(text)
    if m:
        return text if m.group(1).lower() in ("http", "https") else None
    return text if _HOST_LIKE.match(text) else None


def decode_qr_text(image: Image.Image) -> str | None:
    """Return the raw text of the first QR code found, or None. Tries the image, then an enlarged copy."""
    rgb = np.asarray(image.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    detector = cv2.QRCodeDetector()
    text, _, _ = detector.detectAndDecode(bgr)
    if not text:
        big = cv2.resize(bgr, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        text, _, _ = detector.detectAndDecode(big)
    return text or None


def has_qr_code(image: Image.Image) -> bool:
    """Return True when QR geometry is detected, even if its payload cannot be decoded."""
    rgb = np.asarray(image.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    detector = cv2.QRCodeDetector()

    # Detection is separate from decoding: damaged or unsupported payloads still
    # go through the visual QR classifier.
    enlarged = cv2.resize(bgr, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    for candidate in (bgr, enlarged):
        try:
            detected, points = detector.detect(candidate)
        except cv2.error:
            continue
        if detected and points is not None:
            return True
    return False

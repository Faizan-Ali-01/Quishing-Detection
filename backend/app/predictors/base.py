from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from PIL import Image


class ModelNotAvailable(Exception):
    """Raised when a model's files are missing or could not be loaded. The message is safe to show to the user."""


@dataclass(frozen=True)
class Verdict:
    prediction: str  # "benign" | "malicious"
    confidence: float  # score for the predicted class, 0..1. Not a calibrated probability.
    model: str


def to_verdict(p_malicious: float, threshold: float, model: str) -> Verdict:
    """Turn the model's probability of 'malicious' into the verdict the API returns."""
    p = min(1.0, max(0.0, float(p_malicious)))
    if p >= threshold:
        return Verdict("malicious", p, model)
    return Verdict("benign", 1.0 - p, model)


class UrlPredictor(Protocol):
    name: str

    def predict(self, url: str) -> Verdict: ...


class QrPredictor(Protocol):
    name: str

    def predict(self, image: Image.Image) -> Verdict: ...

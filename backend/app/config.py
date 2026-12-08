"""Settings. Everything a model owner may need to change lives in backend/models/config.json
(or the QD_MODELS_DIR environment variable), never in code."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_MODELS_DIR = Path(__file__).resolve().parent.parent / "models"

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000  # guards against decompression bombs
MAX_URL_LENGTH = 2048


@dataclass(frozen=True)
class QrModelSettings:
    name: str = "mobilenetv3-small"
    file: str = "model.pt"  # inside models/qr/
    image_size: int = 224
    mean: tuple[float, float, float] = (0.485, 0.456, 0.406)
    std: tuple[float, float, float] = (0.229, 0.224, 0.225)
    # 2 = two logits (softmax), 1 = a single logit for "malicious" (sigmoid)
    num_outputs: int = 2
    malicious_index: int = 1
    threshold: float = 0.5
    preprocessing: str = "raw"  # legacy/raw/rectified; rectify only after validation


@dataclass(frozen=True)
class UrlModelSettings:
    name: str = "urlbert-tiny-v6-phishbd-2026"
    runtime: str = "transformers"
    max_length: int = 256
    malicious_index: int = 1
    threshold: float = 0.5
    lowercase: bool = False  # set true only if the model was trained on lowercased URLs
    head_directory: str = "heads/phishbd_2026"


@dataclass(frozen=True)
class Settings:
    models_dir: Path = DEFAULT_MODELS_DIR
    qr: QrModelSettings = field(default_factory=QrModelSettings)
    url: UrlModelSettings = field(default_factory=UrlModelSettings)
    cors_origins: tuple[str, ...] = ()

    @property
    def qr_dir(self) -> Path:
        return self.models_dir / "qr"

    @property
    def url_dir(self) -> Path:
        return self.models_dir / "url"


def _pick(cls, raw: dict) -> dict:
    """Keep only known keys, so a typo in config.json is ignored rather than crashing, and convert lists to tuples."""
    out = {}
    for key in cls.__dataclass_fields__:
        if key in raw:
            out[key] = tuple(raw[key]) if isinstance(raw[key], list) else raw[key]
    return out


def load_settings() -> Settings:
    models_dir = Path(os.environ.get("QD_MODELS_DIR", DEFAULT_MODELS_DIR))
    raw: dict = {}
    config_file = models_dir / "config.json"
    if config_file.is_file():
        raw = json.loads(config_file.read_text(encoding="utf-8"))
    origins = tuple(o.strip() for o in os.environ.get("QD_CORS_ORIGINS", "").split(",") if o.strip())
    return Settings(
        models_dir=models_dir,
        qr=QrModelSettings(**_pick(QrModelSettings, raw.get("qr", {}))),
        url=UrlModelSettings(**_pick(UrlModelSettings, raw.get("url", {}))),
        cors_origins=origins,
    )

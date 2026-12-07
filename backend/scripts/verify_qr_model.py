from __future__ import annotations

import secrets
import sys
from pathlib import Path

import qrcode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import load_settings
from app.predictors.qr_model import TorchQrModel


def main() -> None:
    settings = load_settings()
    if settings.qr.num_outputs != 2:
        raise AssertionError(f"Expected 2 QR outputs, got {settings.qr.num_outputs}")

    model = TorchQrModel(settings.qr_dir, settings.qr)
    samples = (
        "https://example.com",
        "https://example.com/" + secrets.token_urlsafe(128),
    )

    for payload in samples:
        image = qrcode.make(payload).convert("RGB")
        verdict = model.predict(image)
        tensor = model._transform(image).unsqueeze(0)
        with model._torch.inference_mode():
            logits = model._model(tensor).flatten()
        if logits.numel() != 2:
            raise AssertionError(f"Expected 2 logits, got {logits.numel()}")
        if not 0.0 <= verdict.confidence <= 1.0:
            raise AssertionError(f"Confidence is outside [0, 1]: {verdict.confidence}")
        print(verdict)


if __name__ == "__main__":
    main()

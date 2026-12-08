"""MobileNetV3 QR inference. QR labels are independent of URLBERT labels."""
from __future__ import annotations

import json
import math
import threading
from pathlib import Path

from PIL import Image, ImageOps

from ..config import QrModelSettings
from .base import ModelNotAvailable, Verdict, to_verdict


def prepare_image(image: Image.Image, mode: str = "raw") -> Image.Image:
    """Keep training-equivalent RGB for ordinary images; handle alpha and EXIF.

    Rectification is opt-in until independent data verifies a benefit. It does
    not decode or regenerate the QR payload, and never invokes the URL model.
    """
    if mode == "legacy":
        return image.convert("RGB")
    if mode not in ("raw", "rectified"):
        raise ValueError(f"Unsupported QR preprocessing: {mode}")
    image = ImageOps.exif_transpose(image)
    if "A" in image.getbands() or "transparency" in image.info:
        rgba = image.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, "white")
        image = Image.alpha_composite(bg, rgba).convert("RGB")
    else:
        image = image.convert("RGB")
    if mode == "raw":
        return image

    import cv2
    import numpy as np

    rgb = np.asarray(image)
    detector = cv2.QRCodeDetector()
    try:
        detected, points = detector.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    except cv2.error:
        return image
    if not detected or points is None:
        return image
    src = np.asarray(points, dtype=np.float32).reshape(-1, 2)
    if src.shape != (4, 2) or not np.isfinite(src).all():
        return image
    if abs(cv2.contourArea(src)) < 16:
        return image
    # Detector corners correspond to the symbol, not the surrounding quiet zone.
    side = 224
    border = 28
    dst = np.float32([[border, border], [side-border-1, border],
                      [side-border-1, side-border-1], [border, side-border-1]])
    matrix = cv2.getPerspectiveTransform(src, dst)
    if not np.isfinite(matrix).all():
        return image
    warped = cv2.warpPerspective(rgb, matrix, (side, side),
                                 flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT,
                                 borderValue=(255, 255, 255))
    # Keep the quiet zone white; do not accidentally retain background graphics.
    warped[:border] = warped[-border:] = 255
    warped[:, :border] = warped[:, -border:] = 255
    return Image.fromarray(warped)


def _validate_settings(directory: Path, settings: QrModelSettings) -> None:
    s = settings
    if s.num_outputs not in (1, 2):
        raise ModelNotAvailable("QR num_outputs must be 1 or 2.")
    if s.num_outputs == 2 and s.malicious_index not in (0, 1):
        raise ModelNotAvailable("QR malicious_index must be 0 or 1.")
    if not math.isfinite(s.threshold) or not 0 <= s.threshold <= 1:
        raise ModelNotAvailable("QR threshold must be within [0, 1].")
    if s.image_size <= 0 or len(s.mean) != 3 or len(s.std) != 3 or not all(
        math.isfinite(x) for x in (*s.mean, *s.std)
    ) or any(x <= 0 for x in s.std):
        raise ModelNotAvailable("Invalid QR image normalization settings.")
    if getattr(s, "preprocessing", "raw") not in ("legacy", "raw", "rectified"):
        raise ModelNotAvailable("Unknown QR preprocessing mode.")
    metadata = directory / "model_metadata.json"
    if not metadata.exists():
        return  # backward compatibility for legacy artifacts and test fixtures
    try:
        info = json.loads(metadata.read_text(encoding="utf-8"))
        if (info["num_classes"] != s.num_outputs or info["image_size"] != s.image_size
                or tuple(info["mean"]) != tuple(s.mean) or tuple(info["std"]) != tuple(s.std)
                or info["input_format"].upper() != "RGB"):
            raise ValueError("QR preprocessing/output settings differ from metadata")
        if s.num_outputs == 2:
            labels = info["class_mapping"]
            if str(labels[str(s.malicious_index)]).lower() != "malicious" or str(
                labels[str(1-s.malicious_index)]
            ).lower() != "benign":
                raise ValueError("QR class mapping differs from metadata")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ModelNotAvailable(f"QR model metadata mismatch: {exc}") from exc


class TorchQrModel:
    def __init__(self, directory: Path, settings: QrModelSettings) -> None:
        path = directory / settings.file
        if not path.is_file():
            raise ModelNotAvailable(f"QR model file not found. Put it at {path}.")
        _validate_settings(directory, settings)
        try:
            import torch
            from torchvision import transforms
        except ImportError as exc:
            raise ModelNotAvailable("PyTorch is not installed. Run: pip install -r requirements-ml.txt") from exc
        self.name = settings.name
        self._s = settings
        self._torch = torch
        self._lock = threading.Lock()
        self._transform = transforms.Compose([
            transforms.Resize((settings.image_size, settings.image_size)),
            transforms.ToTensor(),
            transforms.Normalize(settings.mean, settings.std),
        ])
        self._model = self._load(path, settings)
        # Detect incompatible TorchScript output shape/non-finite outputs at startup.
        try:
            with torch.inference_mode():
                self._checked_logits(torch.zeros(1, 3, settings.image_size, settings.image_size))
        except Exception as exc:
            raise ModelNotAvailable(f"QR model output validation failed: {exc}") from exc

    @staticmethod
    def _load(path: Path, s: QrModelSettings):
        import torch
        from torchvision.models import mobilenet_v3_small
        try:
            model = torch.jit.load(str(path), map_location="cpu")
        except Exception:
            try:
                state = torch.load(str(path), map_location="cpu", weights_only=True)
                if isinstance(state, dict):
                    for key in ("state_dict", "model_state_dict"):
                        if key in state:
                            state = state[key]
                            break
                model = mobilenet_v3_small(weights=None, num_classes=s.num_outputs)
                model.load_state_dict(state, strict=True)
            except Exception as exc:
                raise ModelNotAvailable(
                    "Could not load QR weights. Expected TorchScript or a matching state_dict; "
                    f"check num_outputs={s.num_outputs} and export best_model.pth, not an old checkpoint."
                ) from exc
        model.eval()
        return model

    def _checked_logits(self, x):
        out = self._model(x)
        if not isinstance(out, self._torch.Tensor) or tuple(out.shape) != (1, self._s.num_outputs):
            raise RuntimeError(f"Unexpected QR logits shape: {getattr(out, 'shape', type(out))}")
        if not self._torch.isfinite(out).all().item():
            raise RuntimeError("QR model returned non-finite logits.")
        return out[0]

    def malicious_probability(self, image: Image.Image, *, mode: str | None = None) -> float:
        mode = mode if mode is not None else getattr(self._s, "preprocessing", "raw")
        x = self._transform(prepare_image(image, mode)).unsqueeze(0)
        with self._lock, self._torch.inference_mode():
            logits = self._checked_logits(x)
            if self._s.num_outputs == 1:
                return self._torch.sigmoid(logits[0]).item()
            return self._torch.softmax(logits, dim=0)[self._s.malicious_index].item()

    def predict(self, image: Image.Image) -> Verdict:
        return to_verdict(self.malicious_probability(image), self._s.threshold, self.name)

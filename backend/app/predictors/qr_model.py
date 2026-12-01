"""QR image model (MobileNetV3-Small). Drop the trained file at backend/models/qr/model.pt.

Accepted formats:
  * TorchScript (torch.jit.save): loaded as is.
  * state_dict (torch.save(model.state_dict(), ...)): loaded into torchvision's mobilenet_v3_small.
A pickled full model (torch.save(model)) is refused on purpose: unpickling runs arbitrary code.
"""

from __future__ import annotations

import threading
from pathlib import Path

from PIL import Image

from ..config import QrModelSettings
from .base import ModelNotAvailable, Verdict, to_verdict


class TorchQrModel:
    def __init__(self, directory: Path, settings: QrModelSettings) -> None:
        path = directory / settings.file
        if not path.is_file():
            raise ModelNotAvailable(f"QR model file not found. Put it at {path}.")
        try:
            import torch
            from torchvision import transforms
        except ImportError as e:  # pragma: no cover - depends on the machine
            raise ModelNotAvailable("PyTorch is not installed. Run: pip install -r requirements-ml.txt") from e

        self.name = settings.name
        self._s = settings
        self._torch = torch
        self._lock = threading.Lock()
        self._transform = transforms.Compose(
            [
                transforms.Resize((settings.image_size, settings.image_size)),
                transforms.ToTensor(),
                transforms.Normalize(settings.mean, settings.std),
            ]
        )
        self._model = self._load(path, settings)

    @staticmethod
    def _load(path: Path, s: QrModelSettings):
        import torch
        from torchvision.models import mobilenet_v3_small

        try:
            model = torch.jit.load(str(path), map_location="cpu")
        except Exception:
            try:
                state = torch.load(str(path), map_location="cpu", weights_only=True)
            except Exception as e:
                raise ModelNotAvailable(
                    "Could not read the QR model. Save it as TorchScript (torch.jit.save) or as a "
                    "state_dict (torch.save(model.state_dict(), ...))."
                ) from e
            if isinstance(state, dict) and "state_dict" in state:
                state = state["state_dict"]
            model = mobilenet_v3_small(weights=None, num_classes=s.num_outputs)
            try:
                model.load_state_dict(state)
            except Exception as e:
                raise ModelNotAvailable(
                    f"The QR model weights do not match MobileNetV3-Small with {s.num_outputs} output(s). "
                    "Check num_outputs in models/config.json and how the model head was changed in training."
                ) from e
        model.eval()
        return model

    def predict(self, image: Image.Image) -> Verdict:
        torch = self._torch
        x = self._transform(image.convert("RGB")).unsqueeze(0)
        with self._lock, torch.inference_mode():
            out = self._model(x).flatten()
        if self._s.num_outputs == 1:
            p_mal = torch.sigmoid(out[0]).item()
        else:
            p_mal = torch.softmax(out, dim=0)[self._s.malicious_index].item()
        return to_verdict(p_mal, self._s.threshold, self.name)

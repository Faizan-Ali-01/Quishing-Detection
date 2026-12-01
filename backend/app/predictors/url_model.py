"""URL model (URLBERT-Tiny v6). Drop the fine-tuned model folder into backend/models/url/.

The folder must be what `model.save_pretrained(dir)` and `tokenizer.save_pretrained(dir)` write:
config.json, the weights (model.safetensors or pytorch_model.bin) and the tokenizer files.
"""

from __future__ import annotations

import threading
from pathlib import Path

from ..config import UrlModelSettings
from .base import ModelNotAvailable, Verdict, to_verdict


class TransformersUrlModel:
    def __init__(self, directory: Path, settings: UrlModelSettings) -> None:
        if not (directory / "config.json").is_file():
            raise ModelNotAvailable(f"URL model not found. Put the saved model folder contents in {directory}.")
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as e:  # pragma: no cover - depends on the machine
            raise ModelNotAvailable("PyTorch/transformers are not installed. Run: pip install -r requirements-ml.txt") from e

        self.name = settings.name
        self._s = settings
        self._torch = torch
        self._lock = threading.Lock()
        try:
            # local_files_only: never reach out to the internet at runtime. trust_remote_code stays off.
            self._tokenizer = AutoTokenizer.from_pretrained(str(directory), local_files_only=True)
            self._model = AutoModelForSequenceClassification.from_pretrained(str(directory), local_files_only=True)
        except Exception as e:
            raise ModelNotAvailable(
                "Could not load the URL model. Save it with model.save_pretrained(dir) and tokenizer.save_pretrained(dir)."
            ) from e
        self._model.eval()
        if self._model.config.num_labels < 2:
            raise ModelNotAvailable("The URL model must have at least 2 output labels (benign, malicious).")

    def predict(self, url: str) -> Verdict:
        torch = self._torch
        text = url.lower() if self._s.lowercase else url
        enc = self._tokenizer(text, truncation=True, max_length=self._s.max_length, return_tensors="pt")
        with self._lock, torch.inference_mode():
            logits = self._model(**enc).logits[0]
        p_mal = torch.softmax(logits, dim=0)[self._s.malicious_index].item()
        return to_verdict(p_mal, self._s.threshold, self.name)

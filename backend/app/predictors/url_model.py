"""URL model (URLBERT-Tiny v6). Place the model files under backend/models/url/.

The optional custom classification head is loaded from safe-tensor weights with a local implementation.
"""

from __future__ import annotations

import json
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
            from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as e:  # pragma: no cover - depends on the machine
            raise ModelNotAvailable("PyTorch/transformers are not installed. Run: pip install -r requirements-ml.txt") from e

        self.name = settings.name
        self._s = settings
        self._torch = torch
        self._lock = threading.Lock()
        self._head = None
        try:
            self._tokenizer = AutoTokenizer.from_pretrained(str(directory), local_files_only=True)
            if settings.head_directory:
                from safetensors.torch import load_file

                head_dir = directory / settings.head_directory
                head_config = json.loads((head_dir / "config.json").read_text(encoding="utf-8"))
                labels = head_config.get("id2label", {})
                malicious_label = str(labels.get(str(settings.malicious_index), "")).lower()
                if malicious_label not in {"phishing", "malicious", "malware", "defacement"}:
                    raise ModelNotAvailable(
                        f"URL model label {settings.malicious_index} is not a malicious class: {malicious_label!r}."
                    )

                self._model = AutoModel.from_pretrained(str(directory), local_files_only=True)
                self._head = _smart_head(torch, head_config)
                weights = load_file(str(head_dir / "model.safetensors"), device="cpu")
                head_weights = {
                    key.removeprefix("head."): value
                    for key, value in weights.items()
                    if key.startswith("head.")
                }
                self._head.load_state_dict(head_weights, strict=True)
                self._head.eval()
            else:
                self._model = AutoModelForSequenceClassification.from_pretrained(
                    str(directory), local_files_only=True
                )
        except Exception as e:
            if isinstance(e, ModelNotAvailable):
                raise
            raise ModelNotAvailable(
                "Could not load the URL model. Check that the local encoder, tokenizer, and configured head files are present."
            ) from e
        self._model.eval()
        if self._head is None and self._model.config.num_labels < 2:
            raise ModelNotAvailable("The URL model must have at least 2 output labels (benign, malicious).")

    def predict(self, url: str) -> Verdict:
        torch = self._torch
        text = url.lower() if self._s.lowercase else url
        enc = self._tokenizer(text, truncation=True, max_length=self._s.max_length, return_tensors="pt")
        with self._lock, torch.inference_mode():
            if self._head is None:
                logits = self._model(**enc).logits[0]
            else:
                hidden = self._model(**enc).last_hidden_state.float()
                cls = hidden[:, 0]
                mask = enc["attention_mask"].unsqueeze(-1).float()
                mean = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-6)
                logits = self._head(torch.cat([cls, mean], dim=-1))[0]
        p_mal = torch.softmax(logits, dim=0)[self._s.malicious_index].item()
        return to_verdict(p_mal, self._s.threshold, self.name)


def _smart_head(torch, config: dict):
    nn = torch.nn
    hidden = config["encoder_hidden_size"]
    head_hidden = config["head_hidden_size"]
    dropout = config["head_dropout"]

    class SmartHead(nn.Module):
        def __init__(self):
            super().__init__()
            self.in_norm = nn.LayerNorm(4 * hidden)
            self.in_proj = nn.Sequential(nn.Linear(4 * hidden, head_hidden), nn.GELU(), nn.Dropout(dropout))
            self.res_norm = nn.LayerNorm(head_hidden)
            self.res_dense1 = nn.Linear(head_hidden, head_hidden * 2)
            self.res_act = nn.GELU()
            self.res_drop = nn.Dropout(dropout)
            self.res_dense2 = nn.Linear(head_hidden * 2, head_hidden)
            self.out_norm = nn.LayerNorm(head_hidden)
            self.out_drop = nn.Dropout(dropout)
            self.classifier = nn.Linear(head_hidden, len(config["id2label"]))

        def forward(self, pooled):
            half = pooled.shape[-1] // 2
            cls, mean = pooled[:, :half], pooled[:, half:]
            features = torch.cat([cls, mean, torch.abs(cls - mean), cls * mean], dim=-1)
            features = self.in_proj(self.in_norm(features))
            residual = self.res_dense2(self.res_drop(self.res_act(self.res_dense1(self.res_norm(features)))))
            return self.classifier(self.out_drop(self.out_norm(features + residual)))

    return SmartHead()

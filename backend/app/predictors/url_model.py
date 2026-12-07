"""Local URLBERT predictors for Transformers and ONNX model packages.

Both predictors analyze URL text only and never open or fetch submitted URLs.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

import numpy as np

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


class OnnxUrlModel:
    """Run the exported URLBERT classifier with CPU ONNX Runtime."""

    def __init__(self, directory: Path, settings: UrlModelSettings) -> None:
        self.name = settings.name
        self._settings = settings
        model_info_path = directory / "model_info.json"
        if not model_info_path.is_file():
            raise ModelNotAvailable(f"URL model metadata not found. Put model_info.json in {directory}.")

        try:
            info = json.loads(model_info_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelNotAvailable(f"Could not read URL model metadata: {model_info_path}.") from exc

        model_file = str(info.get("model_file", "urlbert_model.onnx"))
        tokenizer_directory = str(info.get("tokenizer_directory", "tokenizer"))
        model_path = directory / model_file
        tokenizer_path = directory / tokenizer_directory / "tokenizer.json"
        tokenizer_config_path = directory / tokenizer_directory / "tokenizer_config.json"
        for required_path in (model_path, tokenizer_path, tokenizer_config_path):
            if not required_path.is_file():
                raise ModelNotAvailable(f"Required URL model file is missing: {required_path}.")

        metadata_max_length = info.get("max_sequence_length")
        if not isinstance(metadata_max_length, int) or metadata_max_length < 2:
            raise ModelNotAvailable("URL model metadata has an invalid max_sequence_length.")
        if settings.max_length != metadata_max_length:
            raise ModelNotAvailable(
                f"URL max_length mismatch: backend config says {settings.max_length}, "
                f"but model_info.json says {metadata_max_length}. Update backend/models/config.json."
            )

        phishing_index = info.get("phishing_probability_index")
        if not isinstance(phishing_index, int) or phishing_index not in (0, 1):
            raise ModelNotAvailable("URL model metadata must define phishing_probability_index as 0 or 1.")
        if settings.malicious_index != phishing_index:
            raise ModelNotAvailable(
                f"URL class mapping mismatch: backend config says malicious_index={settings.malicious_index}, "
                f"but model_info.json says phishing_probability_index={phishing_index}."
            )

        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:  # pragma: no cover - depends on installation
            raise ModelNotAvailable(
                "ONNX URL inference dependencies are missing. Run: "
                "pip install -r requirements-ml.txt"
            ) from exc

        try:
            tokenizer_config = json.loads(tokenizer_config_path.read_text(encoding="utf-8"))
            pad_token = tokenizer_config.get("pad_token", "[PAD]")
            self._tokenizer = Tokenizer.from_file(str(tokenizer_path))
            pad_id = self._tokenizer.token_to_id(pad_token)
            if pad_id is None:
                raise ValueError(f"Padding token {pad_token!r} is absent from tokenizer.json")
            self._tokenizer.enable_truncation(max_length=metadata_max_length)
            self._tokenizer.enable_padding(
                direction="right",
                length=metadata_max_length,
                pad_id=pad_id,
                pad_type_id=int(tokenizer_config.get("pad_token_type_id", 0)),
                pad_token=pad_token,
            )
            self._session = ort.InferenceSession(
                str(model_path),
                providers=["CPUExecutionProvider"],
            )
        except Exception as exc:
            raise ModelNotAvailable(
                "Could not initialize the ONNX URL model or its matching tokenizer. "
                "Check that the model package is complete and the dependencies are compatible."
            ) from exc

        self._max_length = metadata_max_length
        self._input_names = list(info.get("input_names", ["input_ids", "attention_mask"]))
        self._output_names = list(info.get("output_names", ["logits"]))
        if len(self._input_names) != 2 or len(self._output_names) != 1:
            raise ModelNotAvailable("URL model metadata must define two inputs and one logits output.")
        self._input_ids_name, self._attention_mask_name = self._input_names
        self._output_name = self._output_names[0]
        available_inputs = {item.name for item in self._session.get_inputs()}
        available_outputs = {item.name for item in self._session.get_outputs()}
        if not set(self._input_names).issubset(available_inputs) or self._output_name not in available_outputs:
            raise ModelNotAvailable("ONNX model input/output names do not match model_info.json.")
        self._lock = threading.Lock()

    def predict(self, url: str) -> Verdict:
        text = url.lower() if self._settings.lowercase else url
        try:
            encoded = self._tokenizer.encode(text)
            input_ids = np.asarray([encoded.ids], dtype=np.int64)
            attention_mask = np.asarray([encoded.attention_mask], dtype=np.int64)
            with self._lock:
                logits = self._session.run(
                    [self._output_name],
                    {
                        self._input_ids_name: input_ids,
                        self._attention_mask_name: attention_mask,
                    },
                )[0]
        except Exception as exc:
            raise RuntimeError("URL model inference failed.") from exc

        scores = np.asarray(logits, dtype=np.float64)
        if scores.shape != (1, 2):
            raise RuntimeError(f"URL model returned an unexpected logits shape: {scores.shape}.")
        shifted = scores[0] - np.max(scores[0])
        probabilities = np.exp(shifted)
        probabilities /= probabilities.sum()
        phishing_probability = float(probabilities[self._settings.malicious_index])
        return to_verdict(phishing_probability, self._settings.threshold, self.name)

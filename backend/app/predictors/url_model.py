"""ONNX Runtime predictor for the project's exported URLBERT model.

Expected package layout::

    backend/models/url/
      urlbert_model.onnx
      model_info.json
      tokenizer/tokenizer.json
      tokenizer/tokenizer_config.json

The tokenizer and ONNX graph must come from the same export. The model reads URL
text only; it never opens or fetches the submitted URL.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

import numpy as np

from ..config import UrlModelSettings
from .base import ModelNotAvailable, Verdict, to_verdict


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

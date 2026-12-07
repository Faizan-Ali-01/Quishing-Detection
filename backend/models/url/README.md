# Legacy URLBERT portable ONNX model

This directory contains the earlier exported URLBERT-Tiny v6 ONNX classifier. The active URL model is the Transformers-based PhishBD 2026 head in the parent directory. To use this legacy ONNX package, set `runtime` to `onnx`, `max_length` to `64`, and `malicious_index` to `0` in `../config.json`. Keep the ONNX graph, metadata, and tokenizer files together.

## Package contents

- `urlbert_model.onnx` — two-class URL classifier.
- `model_info.json` — architecture, input/output names, class mapping, sequence length, threshold, and export verification metadata.
- `tokenizer/` — the tokenizer JSON and its configuration from the same training/export run.

## Inference details

The backend's optional ONNX runtime loads the graph with ONNX Runtime and the tokenizer with the `tokenizers` package. It does not require the training-time PyTorch checkpoint. Install the backend inference dependencies from `backend/requirements-ml.txt`.

The model expects `input_ids` and `attention_mask`, padded/truncated to 64 tokens. Its output is two logits: class `0` is **Phishing** and class `1` is **Legitimate**. The phishing probability is the softmax probability at index `0`; the current decision threshold is `0.5`.

The tokenizer contains its own configured normalization. Do not independently lowercase, normalize, replace, or otherwise preprocess URLs before tokenization unless the model is retrained and re-exported with that same behavior.

## Important

Do not replace `tokenizer/tokenizer.json` with a tokenizer from another checkpoint. The ONNX model and tokenizer are a matched pair. See `../README.md` for the backend's model-storage and configuration instructions.

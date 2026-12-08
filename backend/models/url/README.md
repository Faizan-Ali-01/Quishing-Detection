# URLBERT-Tiny v6 — Custom ONNX Model

This is the project's active URL classifier. The ONNX graph and tokenizer were exported from the URLBERT model trained for this project.

## Package contents

- `urlbert_model.onnx` — trained two-class URL classifier.
- `model_info.json` — architecture, inputs/outputs, class mapping, sequence length, threshold, checkpoint and export-verification metadata.
- `tokenizer/tokenizer.json` and `tokenizer/tokenizer_config.json` — matching tokenizer files from the same export.

## Runtime and configuration

The active configuration is in `backend/models/config.json`:

- Runtime: `onnx`
- Maximum sequence length: `64`
- Malicious class index: `0`
- Class 0: **Phishing**
- Class 1: **Legitimate**
- Decision threshold: `0.5`

The backend loads the graph with ONNX Runtime and the tokenizer with the `tokenizers` package. It does not need the training-time PyTorch checkpoint or Transformers for URL inference. Install the project's ML requirements with `pip install -r requirements-ml.txt`.

Do not independently replace or modify the tokenizer: it is a matched pair with the ONNX graph. The backend does not fetch submitted URLs; it only analyzes their text.

## Export verification

The supplied `model_info.json` records a successful ONNX checker run and CPU inference comparison against the PyTorch export: maximum absolute logit difference approximately `9.54e-07`, with matching predicted classes on three verification samples. This validates export consistency on those samples; it is not an independent accuracy evaluation.

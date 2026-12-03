# Model storage and configuration

The backend loads model artifacts from this directory. Settings are in `config.json`; the model files must match the preprocessing and label mapping used during training.

## URLBERT-Tiny v6 (ONNX)

The current URL model is an ONNX export. Keep this package together:

```text
models/url/
├── urlbert_model.onnx
├── model_info.json
├── README.md
└── tokenizer/
    ├── tokenizer.json
    └── tokenizer_config.json
```

The backend loads the ONNX graph with ONNX Runtime and the exact tokenizer JSON with the `tokenizers` library. It does not need the PyTorch training checkpoint to run inference.

The current model metadata specifies:

- Class `0`: Phishing
- Class `1`: Legitimate
- Phishing probability index: `0`
- Maximum sequence length: `64`
- Decision threshold: `0.5`

These values are reflected in `config.json`. The loader checks that the configured maximum length and malicious class index agree with `model_info.json` to prevent silent label/shape mismatches. The tokenizer's own normalizer performs its configured normalization; `lowercase` in backend config should remain `false` unless additional lowercasing was explicitly used in the training pipeline.

Do not replace the tokenizer independently of the ONNX graph. They are a matched export.

## QR image model (MobileNetV3-Small)

When available, place the trained QR model at `models/qr/model.pt`. The loader accepts either:

- A state dictionary saved with `torch.save(model.state_dict(), path)` for the expected torchvision MobileNetV3-Small architecture and configured output count.
- A TorchScript model saved with `torch.jit.script(model.eval()).save(path)`.

A pickled full Python model is intentionally refused because unpickling can execute arbitrary code.

Check `config.json -> qr` against the actual training pipeline:

| Setting | Meaning |
|---|---|
| `image_size` | Input width and height |
| `mean`, `std` | Per-channel normalization |
| `num_outputs` | Two logits or one sigmoid logit |
| `malicious_index` | Output index representing malicious for a two-logit model |
| `threshold` | Inclusive malicious-probability decision threshold |

The QR training artifact was not present in the supplied project archive. Do not claim the QR model is operational until the correct trained file has been added and tested.

## Health check

Start the backend and visit `http://127.0.0.1:8000/api/health`. A model reports `loaded: true` when its files and runtime load successfully. Otherwise, the response includes a problem message.

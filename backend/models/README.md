# Where the trained models go

The backend loads both models from this folder when it starts. No code changes are needed.

```
models/
  config.json     settings that must match how each model was trained (edit this, not the code)
  qr/
    model.pt      the QR image model (MobileNetV3-Small)
  url/
    urlbert_model.onnx, model_info.json, tokenizer/   active URLBERT-Tiny v6 ONNX package
```

## QR image model: `qr/model.pt`

Either of these works:

```python
# 1. weights only (simplest). The backend builds torchvision's mobilenet_v3_small(num_classes=2) and loads them.
torch.save(model.state_dict(), "model.pt")

# 2. TorchScript
torch.jit.script(model.eval()).save("model.pt")
```

Prefer the state_dict. On Python 3.14, PyTorch warns that TorchScript is deprecated and may break.

A whole pickled model (`torch.save(model, ...)`) is **refused on purpose**, because loading it can run arbitrary code.

Things in `config.json -> qr` that must match training:

| key | meaning |
|---|---|
| `image_size` | the size images were resized to (default 224) |
| `mean`, `std` | normalization values (default: ImageNet) |
| `num_outputs` | `2` = two logits (benign, malicious); `1` = one logit for "malicious" |
| `malicious_index` | which of the two outputs means malicious (default 1) |
| `threshold` | probability of malicious at or above which the verdict is "malicious" |

If your model head was changed differently from a plain `Linear(1024, num_outputs)`, use TorchScript.

### Training provenance

- Dataset: Kaggle `samahsadiq/benign-and-malicious-qr-codes`; labels come from the folder names.
- Exact duplicate files were removed by SHA-256 before a stratified 70/15/15 split with seed 42.
- Evaluation preprocessing: `Resize((224, 224))`, `ToTensor`, then ImageNet normalization.
- Fine-tuning used two stages: classifier head only, then the head and feature blocks 10-12.
- Class mapping: `0` = Benign, `1` = Malicious.
- The included `model.pt` is a PyTorch `state_dict`, saved with `torch.save(model.state_dict(), ...)`; it is not a pickled model.
- Test metrics: **TBD - see notebook section 13**.

### Limitations

Labels come from folder names. Exact-duplicate removal does not remove near-duplicates or repeated QR payloads, so reported scores may be optimistic. Evaluate on independent, current data before claiming real-world effectiveness.

Verify the included model from `backend/` after installing the development and ML requirements:

```powershell
.venv\Scripts\python scripts\verify_qr_model.py
```

## URL model: custom URLBERT-Tiny v6 ONNX

The active URL classifier is the ONNX model trained for this project. Its package is stored in `models/url/`:

- `urlbert_model.onnx` — trained two-class classifier.
- `model_info.json` — architecture, input/output names, class mapping, sequence length, threshold and export verification.
- `tokenizer/tokenizer.json` and `tokenizer/tokenizer_config.json` — matching tokenizer files.

The active settings in `models/config.json -> url` are:

| key | value | meaning |
|---|---|---|
| `name` | `urlbert-tiny-v6-faizan-onnx` | model identifier returned by the API |
| `runtime` | `onnx` | use ONNX Runtime rather than Transformers |
| `max_length` | `64` | maximum token sequence length |
| `malicious_index` | `0` | class 0 is Phishing |
| `threshold` | `0.5` | threshold for a malicious verdict |
| `lowercase` | `false` | do not apply extra lowercasing before the tokenizer |

Class mapping: `0 = Phishing`, `1 = Legitimate`. The ONNX graph expects `input_ids` and `attention_mask` and returns `logits`. The backend uses ONNX Runtime and the `tokenizers` package; it does not need the training-time PyTorch checkpoint or Transformers for URL inference.

The supplied `model_info.json` records successful ONNX checker and CPU inference verification, with a maximum absolute logit difference of approximately `9.54e-07` against the source model on three verification samples. This checks export consistency, not independent model accuracy. Evaluate on an independent, current dataset before making effectiveness claims.

Do not replace the tokenizer independently of the ONNX graph. They must come from the same export. Submitted URLs are treated as text and are never fetched by the backend.

## Check that it worked

Start the backend and open `http://127.0.0.1:8000/api/health`. Each model shows `"loaded": true`, or a `problem` that says what to fix.
The website shows the same status in its footer.

The selected QR and URL model weights, metadata, and tokenizer files are tracked in git. Other files under `models/qr/` and `models/url/` remain git-ignored.

## Legacy URLBERT ONNX package

The previous ONNX export remains in `models/url/` for compatibility. To use it, set `"runtime": "onnx"`, `"max_length": 64`, and `"malicious_index": 0` in `config.json`. Keep `urlbert_model.onnx`, `model_info.json`, and the contents of `tokenizer/` together. The ONNX loader checks the configured sequence length and malicious class index against the package metadata.

Do not replace the ONNX tokenizer independently of its graph; they are a matched export.

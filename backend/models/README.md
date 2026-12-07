# Where the trained models go

The backend loads both models from this folder when it starts. No code changes are needed.

```
models/
  config.json     settings that must match how each model was trained (edit this, not the code)
  qr/
    model.pt      the QR image model (MobileNetV3-Small)
  url/
    config.json, model.safetensors, tokenizer files, heads/phishbd_2026/   URLBERT-Tiny v6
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

## URL model: URLBERT-Tiny v6

The included URL classifier uses the `phishbd_2026` head from
[CrabInHoney/urlbert-tiny-v6](https://huggingface.co/CrabInHoney/urlbert-tiny-v6), pinned to revision
`020744435b3be870dabb2bba0b41237bea69b84b` (Apache-2.0). The upstream model card reports 97.27% accuracy for
this head on its dataset and ranks the v6 encoder first in its site-aware benchmark (AUROC 0.9928, F1 0.9302).
These are upstream-reported metrics, not independent evaluation of this application.

The head labels are `0 = legitimate` and `1 = phishing`; `malicious_index` must therefore be `1`. The model uses up
to 256 tokens and does not lowercase URL text. The backend loads the local encoder and tokenizer with
`local_files_only=True`, and loads the head's safetensors into a local implementation; it does not execute
Hugging Face `trust_remote_code` code or download files at runtime.

The encoder config's BOS/EOS token IDs are aligned locally to the tokenizer's CLS/SEP IDs (`1` and `2`); the
upstream config's original IDs were outside its 8,193-token vocabulary.

The reported scores depend on the upstream datasets and do not guarantee current real-world detection. Re-evaluate
on independent, current URLs before making effectiveness claims.

## Check that it worked

Start the backend and open `http://127.0.0.1:8000/api/health`. Each model shows `"loaded": true`, or a `problem` that says what to fix.
The website shows the same status in its footer.

The selected QR and URL model weights, metadata, and tokenizer files are tracked in git. Other files under `models/qr/` and `models/url/` remain git-ignored.

## Legacy URLBERT ONNX package

The previous ONNX export remains in `models/url/` for compatibility. To use it, set `"runtime": "onnx"`, `"max_length": 64`, and `"malicious_index": 0` in `config.json`. Keep `urlbert_model.onnx`, `model_info.json`, and the contents of `tokenizer/` together. The ONNX loader checks the configured sequence length and malicious class index against the package metadata.

Do not replace the ONNX tokenizer independently of its graph; they are a matched export.

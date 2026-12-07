# Where the trained models go

The backend loads both models from this folder when it starts. No code changes are needed.

```
models/
  config.json     settings that must match how each model was trained (edit this, not the code)
  qr/
    model.pt      the QR image model (MobileNetV3-Small)
  url/
    config.json, model.safetensors (or pytorch_model.bin), tokenizer files...   the URL model (URLBERT-Tiny)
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

## URL model: the `url/` folder

Save the fine-tuned model **and** its tokenizer into this folder:

```python
model.save_pretrained("backend/models/url")
tokenizer.save_pretrained("backend/models/url")
```

Settings in `config.json -> url`: `max_length`, `malicious_index`, `threshold`, and `lowercase`
(set it to `true` only if the training data was lowercased). The model is loaded from disk only; the backend never downloads anything.

## Check that it worked

Start the backend and open `http://127.0.0.1:8000/api/health`. Each model shows `"loaded": true`, or a `problem` that says what to fix.
The website shows the same status in its footer.

The QR model weights and metadata are tracked in git. Other files under `models/qr/` and all files under `models/url/` remain git-ignored.

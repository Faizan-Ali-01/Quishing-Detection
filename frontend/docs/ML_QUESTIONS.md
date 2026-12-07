# Settings the model owners must confirm

The backend loads the models without code changes, but it assumes the settings below. Each one has to match how the model was
trained, or predictions will be wrong without any error. Confirm each row, then edit `backend/models/config.json` if it differs.
How to save the files: [../../backend/models/README.md](../../backend/models/README.md).

## Both models

| Assumption (default) | Confirmed? / actual value |
|---|---|
| Output index 1 means "malicious", index 0 "benign" (`malicious_index`) | |
| Decision threshold 0.5 on the probability of malicious (`threshold`) | |
| CPU inference is acceptable. How long does one prediction take? | |
| Versions used for training (Python, PyTorch, `transformers`) | |

## QR image model (MobileNetV3-Small)

| Assumption (default) | Confirmed? / actual value |
|---|---|
| Saved as a state_dict or TorchScript at `qr/model.pt` (not a pickled full model) | |
| torchvision `mobilenet_v3_small` with the last layer replaced by `Linear(1024, 2)` | |
| Input resized to 224x224, RGB, ImageNet mean/std (`image_size`, `mean`, `std`) | |
| Two logits, softmax (`num_outputs` 2). Use 1 if it is a single sigmoid logit | |

## URL model (URLBERT-Tiny v6, PhishBD 2026 head)

| Assumption (default) | Confirmed? / actual value |
|---|---|
| Encoder/tokenizer and `heads/phishbd_2026` files are present under `url/` | Confirmed |
| Local SmartHead implementation over ModernBERT, with 2 labels | Confirmed |
| Runtime selected by `url.runtime` (`transformers`; legacy ONNX is optional) | Confirmed |
| Max length 256 (`max_length`) | Confirmed |
| Label 0 is legitimate, label 1 is phishing (`malicious_index` 1) | Confirmed |
| URLs are not lowercased before inference (`lowercase` false) | Confirmed |

## Decisions for the team

- Is a score near the threshold ever reported as "inconclusive"? That needs a threshold tuned on validation data. The site shows only benign / malicious.
- QR decoding happens in the backend (OpenCV). The URL model then runs on the decoded link. The QR-image model owner should agree this is the intended pipeline.

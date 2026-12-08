# Quishing Detection backend

FastAPI service for URL-text and QR-image analysis. The service is stateless: it does not retain submitted URLs, images, or results, and it does not visit submitted URLs.

## Requirements

Python 3.10 or newer. From this directory, create and activate a virtual environment, then install:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install -r requirements-ml.txt
```

`requirements-ml.txt` installs PyTorch/torchvision for the QR predictor and ONNX Runtime/tokenizers for the active URLBERT ONNX predictor. Transformers/safetensors remain available for the optional Transformers runtime. On CPU-only Windows/Linux machines, use the official PyTorch CPU installation instructions if the default PyTorch wheel is unsuitable.

## Model files

Follow [models/README.md](models/README.md). The QR MobileNetV3-Small weights are included in `models/qr/`. The active URL classifier is the project's custom URLBERT-Tiny v6 ONNX graph and matching tokenizer under `models/url/`. Its runtime, 64-token sequence length, and phishing class index are selected in `models/config.json`.

## Run

```bash
uvicorn app.main:app --reload --port 8000
```

- Health: <http://127.0.0.1:8000/api/health>
- Interactive API documentation: <http://127.0.0.1:8000/api/docs>

The server can start when a model is unavailable. The affected endpoint returns `503 MODEL_UNAVAILABLE`, and the health endpoint reports the loading problem.

## Endpoints

See [../frontend/docs/API_CONTRACT.md](../frontend/docs/API_CONTRACT.md).

- `GET /api/health`: reports whether each model loaded.
- `POST /api/analyze/url`: accepts a URL string and analyzes its text.
- `POST /api/analyze/qr`: accepts an image, first rejects it with `422 QR_NOT_FOUND` if no QR geometry is detected, then runs the QR-image predictor and attempts to decode it. If the decoded content is a web URL, it also runs the configured URL model on that URL string.

## Tests

```bash
pytest
```

API tests use stand-in predictors to verify validation and response contracts. Loader tests verify supported model formats when their runtime dependencies are installed. Neither test group establishes model accuracy or validates the complete real-world threat-detection performance.

## Configuration

`models/config.json` contains model-specific settings, including the URL model runtime (`transformers` or `onnx`). The active ONNX package requires `runtime: onnx`, `max_length: 64`, and `malicious_index: 0`. `QD_MODELS_DIR` can point to another directory containing `config.json`, `qr/`, and `url/`. `QD_CORS_ORIGINS` accepts a comma-separated list of allowed browser origins; the local Vite proxy normally avoids needing a separate CORS setting during development.

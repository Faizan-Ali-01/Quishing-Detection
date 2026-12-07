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

`requirements-ml.txt` installs PyTorch/torchvision and Transformers/safetensors for the QR and active URL predictors. It also includes ONNX Runtime/tokenizers for the retained legacy URLBERT ONNX predictor. On CPU-only Windows/Linux machines, use the official PyTorch CPU installation instructions if the default PyTorch wheel is unsuitable.

## Model files

Follow [models/README.md](models/README.md). The QR MobileNetV3-Small weights and the URLBERT-Tiny v6 encoder, tokenizer, and PhishBD 2026 head are included in `models/`. The legacy ONNX package is retained under `models/url/`; select its runtime in `models/config.json` if needed.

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
- `POST /api/analyze/qr`: accepts a QR image, attempts to decode it, and runs the QR-image predictor. If the decoded content is a web URL, it also runs the configured URL model on that URL string.

## Tests

```bash
pytest
```

API tests use stand-in predictors to verify validation and response contracts. Loader tests verify supported model formats when their runtime dependencies are installed. Neither test group establishes model accuracy or validates the complete real-world threat-detection performance.

## Configuration

`models/config.json` contains model-specific settings, including the URL model runtime (`transformers` or `onnx`). When using the legacy ONNX package, set `max_length` to 64 and `malicious_index` to 0 as well. `QD_MODELS_DIR` can point to another directory containing `config.json`, `qr/`, and `url/`. `QD_CORS_ORIGINS` accepts a comma-separated list of allowed browser origins; the local Vite proxy normally avoids needing a separate CORS setting during development.

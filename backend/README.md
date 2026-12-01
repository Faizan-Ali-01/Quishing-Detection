# Quishing Detection backend

FastAPI service that runs the two models behind the website. It is **stateless**: it keeps no images, URLs or
results, does not log what you submit, and never opens a submitted URL (the URL model reads the text only).

## Set up (once)

Requires Python 3.10+.

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
# CPU-only PyTorch is much smaller than the default build:
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-ml.txt
```

## Add your models

Follow [models/README.md](models/README.md): put the QR model at `models/qr/model.pt` and the saved URL model folder in `models/url/`.

## Run

```powershell
uvicorn app.main:app --port 8000
```

Then check <http://127.0.0.1:8000/api/health> and run the website with `npm run dev` in `../frontend`.
Interactive API docs: <http://127.0.0.1:8000/api/docs>.

If a model file is missing, the server still starts. The affected endpoint answers `503 MODEL_UNAVAILABLE` with a message
saying what is missing, and the website shows it.

## Endpoints

See [../frontend/docs/API_CONTRACT.md](../frontend/docs/API_CONTRACT.md). In short:

- `GET /api/health`: which models are loaded
- `POST /api/analyze/url` with `{"url": "..."}`
- `POST /api/analyze/qr` with an `image` file field. The server decodes the QR code (OpenCV), runs the QR image model on the picture,
  and runs the URL model on the decoded link if it is a web link.

## Tests

```powershell
pytest
```

`tests/test_api.py` checks the web layer with stand-in models. `tests/test_loaders.py` builds tiny random models in a temp folder
to prove the loading code works; it is skipped if PyTorch is not installed. **Neither says anything about your real models' accuracy.**

## Settings

| Environment variable | Meaning |
|---|---|
| `QD_MODELS_DIR` | folder containing `qr/`, `url/` and `config.json` (default: `backend/models`) |
| `QD_CORS_ORIGINS` | comma-separated origins allowed to call the API from a browser. Not needed in development (Vite proxies `/api`) |

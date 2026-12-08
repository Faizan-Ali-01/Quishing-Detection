# Quishing Detection

A cybersecurity project exploring deep-learning-based detection of **quishing** (QR-code phishing) and phishing URLs. The intended system combines QR-image analysis with URL-text analysis through a web application.

## Project components

- **QR-image branch:** MobileNetV3-Small classifier with trained weights at `backend/models/qr/model.pt`.
- **URL branch:** the project's custom-trained URLBERT-Tiny v6 ONNX classifier, loaded locally with ONNX Runtime and its matching tokenizer.
- **Backend:** FastAPI service that exposes URL and QR analysis endpoints.
- **Frontend:** React + TypeScript + Vite application.

The QR and URL models are separate classifiers. When a QR image contains a web URL, the backend can decode the URL and pass its text to the URL classifier. Submitted URLs are analyzed as text; the backend does not visit them.

## Repository layout

```text
backend/                 FastAPI application, predictors, tests and model package
frontend/                React + TypeScript user interface
Notebooks/qr/            QR model training notebook
Notebooks/url/           URLBERT training notebook
docs/                    Project architecture and model documentation
.github/workflows/       Automated checks
```

## Current model status

| Component | Current status |
|---|---|
| QR image classifier | MobileNetV3-Small weights included at `backend/models/qr/model.pt` |
| QR training notebook | `Notebooks/qr/QR_Model_MobileNetV3.ipynb` |
| URL classifier | Custom-trained URLBERT-Tiny v6 ONNX model configured as the active URL model |
| URLBERT training notebook | `Notebooks/url/urlbert_training.ipynb` |
| Frontend/backend integration | Implemented; verify locally using the setup instructions below |

The visual QR prediction does not replace decoding and checking the encoded URL. QR labels come from folder names; exact-duplicate removal does not remove near-duplicates or repeated QR payloads, so reported scores may be optimistic. Evaluate both models on independent, current data before making real-world effectiveness claims. The upstream URLBERT metrics are not independent evaluations of this application.

## Requirements

- Python 3.10 or newer
- Node.js 22 or a compatible current LTS release
- npm
- Git

The backend has lightweight API dependencies and separate ML inference dependencies. The QR predictor uses PyTorch/torchvision; the active URLBERT ONNX predictor uses ONNX Runtime and `tokenizers`.

## Run the backend

Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install -r requirements-ml.txt
uvicorn app.main:app --reload --port 8000
```

Linux/macOS:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install -r requirements-ml.txt
uvicorn app.main:app --reload --port 8000
```

Check `http://127.0.0.1:8000/api/health` for model loading status and `http://127.0.0.1:8000/api/docs` for the API documentation.

The active URLBERT-Tiny v6 ONNX package must remain together:

```text
backend/models/url/
├── urlbert_model.onnx
├── model_info.json
└── tokenizer/
    ├── tokenizer.json
    └── tokenizer_config.json
```

The URL model is configured as `runtime: onnx`, `max_length: 64`, and `malicious_index: 0` in `backend/models/config.json`. The QR endpoint rejects images without detected QR geometry before running the visual classifier. A detected QR whose payload cannot be decoded can still be classified visually. The included QR model is at `backend/models/qr/model.pt`; its architecture, preprocessing, output count and malicious class index must match the configuration.

## Run the frontend

```bash
cd frontend
npm ci
npm run dev
```

Use the local Vite development proxy configured by the frontend project to communicate with the backend. See [frontend/README.md](frontend/README.md) for frontend-specific details.

## Run tests

Backend:

```bash
cd backend
pytest
```

Frontend:

```bash
cd frontend
npm test
npm run lint
npm run build
```

Model-loader tests that require optional ML packages may be skipped when those packages are not installed. API tests using test doubles do not measure model accuracy.

## Training and data

The QR training workflow is documented in [`Notebooks/qr/QR_Model_MobileNetV3.ipynb`](Notebooks/qr/QR_Model_MobileNetV3.ipynb). The URLBERT training workflow is documented in [`Notebooks/url/urlbert_training.ipynb`](Notebooks/url/urlbert_training.ipynb). Training datasets are not included in this repository, so a fresh clone alone is not sufficient to reproduce the complete training runs.

Do not commit private, licensed, or otherwise restricted datasets. Keep raw datasets, generated tokenized tensors, and training checkpoints outside normal Git history unless their redistribution is explicitly permitted. See [docs/architecture.md](docs/architecture.md) for the current component flow.

## Security and privacy

- The backend analyzes URL strings and does not open submitted URLs.
- Do not commit API keys, passwords, `.env` files, private datasets, or credentials.
- Report security issues privately using the process in [SECURITY.md](SECURITY.md).

## License

No project license has been selected yet. Until one is added, do not assume that this repository or its model/data artifacts may be reused or redistributed. Check the licenses of the upstream base model, datasets, and dependencies separately before choosing a project license.

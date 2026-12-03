# Quishing Detection

A student cybersecurity project exploring deep-learning-based detection of **quishing** (QR-code phishing) and phishing URLs. The intended system combines QR-image analysis with URL-text analysis through a web application.

## Project components

- **QR-image branch:** planned MobileNetV3-Small classifier for QR images. The supplied repository currently contains the loader and API integration, but the trained QR model artifact was not included in the supplied project files.
- **URL branch:** URLBERT-Tiny v6 classifier exported to ONNX for CPU inference. The matching tokenizer and model metadata are stored with the ONNX file under `backend/models/url/`.
- **Backend:** FastAPI service that exposes URL and QR analysis endpoints.
- **Frontend:** React + TypeScript + Vite application.

The QR and URL models are separate classifiers. When a QR image contains a web URL, the backend can decode the URL and pass its text to the URL classifier. Submitted URLs are analyzed as text; the backend does not visit them.

## Repository layout

```text
backend/                 FastAPI application, predictors, tests and model package
frontend/                React + TypeScript user interface
notebooks/qr/            QR model training notebooks (when added)
notebooks/url/           URLBERT training notebook
docs/                    Project architecture and model documentation
.github/workflows/       Automated checks
```

## Current model status

| Component | Current status |
|---|---|
| URLBERT ONNX package | Included in `backend/models/url/` |
| URLBERT tokenizer | Included with the ONNX package |
| URLBERT training notebook | `notebooks/url/urlbert_training.ipynb` |
| QR model loader | Implemented; trained weights were not present in the supplied archive |
| Frontend/backend integration | Implemented in the project; verify locally using the setup instructions below |

The recorded URLBERT evaluation files belong to the supplied training run. They are not a guarantee of performance on unseen, current phishing campaigns. Evaluate on independent, up-to-date data before making real-world effectiveness claims.

## Requirements

- Python 3.10 or newer
- Node.js 22 or a compatible current LTS release
- npm
- Git

The backend has lightweight API dependencies and separate ML inference dependencies. The URL model uses ONNX Runtime and the matching `tokenizers` tokenizer. The QR predictor requires PyTorch and torchvision.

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

The URLBERT package must remain together:

```text
backend/models/url/
├── urlbert_model.onnx
├── model_info.json
├── README.md
└── tokenizer/
    ├── tokenizer.json
    └── tokenizer_config.json
```

The QR model, when available, belongs at `backend/models/qr/model.pt`. Its architecture, preprocessing, output count and malicious class index must match `backend/models/config.json`.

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

The URLBERT training workflow is documented in [`notebooks/url/urlbert_training.ipynb`](notebooks/url/urlbert_training.ipynb). It expects the source dataset to be made available at the path configured in the notebook. The original source dataset was not included in the supplied Drive archive, so a fresh clone alone is not sufficient to reproduce the complete training run.

Do not commit private, licensed, or otherwise restricted datasets. Keep raw datasets, generated tokenized tensors, and training checkpoints outside normal Git history unless their redistribution is explicitly permitted. See [docs/architecture.md](docs/architecture.md) for the current component flow.

## Security and privacy

- The backend analyzes URL strings and does not open submitted URLs.
- Do not commit API keys, passwords, `.env` files, private datasets, or credentials.
- Report security issues privately using the process in [SECURITY.md](SECURITY.md).

## License

No project license has been selected yet. Until one is added, do not assume that this repository or its model/data artifacts may be reused or redistributed. Check the licenses of the upstream base model, datasets, and dependencies separately before choosing a project license.

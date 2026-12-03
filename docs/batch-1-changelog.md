# Batch 1 change log

This batch aligns the URLBERT deployment code with the ONNX package supplied in the project Drive archive and improves the repository foundation.

## Changed

- Replaced the Transformers URL predictor with an ONNX Runtime predictor using the matching `tokenizers` JSON package.
- Updated URLBERT configuration to sequence length 64 and phishing class index 0.
- Added the ONNX model, model metadata, and matching tokenizer under `backend/models/url/`.
- Updated ML inference dependencies for ONNX Runtime and `tokenizers`.
- Replaced the old root-level notebook with the newer training notebook at `notebooks/url/urlbert_training.ipynb`; cleared saved cell outputs and execution counters for a clean source-control copy.
- Expanded the root and backend model documentation; corrected the frontend's URLBERT class mapping documentation.
- Updated ignore rules so datasets/checkpoints/secrets stay out of Git while the URLBERT deployment package remains trackable.
- Added a basic GitHub Actions workflow, security reporting guidance, and an architecture overview.
- Added ONNX predictor unit tests, including an optional smoke test against the real packaged ONNX artifact.

## Verification performed in the editing environment

- Backend test suite: 34 passed, 1 skipped.
- Python source compilation: passed.
- Backend configuration and model metadata JSON parsing: passed.
- Notebook JSON validation: passed (17 cells, 15 code cells).
- Git ignore checks: ONNX model and tokenizer files are trackable; `.pt`, `.safetensors`, and `.env` files are ignored; `.env.mock` remains trackable.

## Not verified yet

- The real ONNX inference smoke test was skipped because ONNX Runtime and `tokenizers` were not installed in the editing environment and package installation was unavailable due to network/DNS restrictions. The CI workflow installs these dependencies so the smoke test can run after pushing.
- Frontend tests, lint, and production build were not run because frontend npm dependencies were not installed in this environment.
- The trained QR model was not present in the supplied files and remains unavailable for end-to-end QR model inference.
- No project license was added because the upstream model and dataset redistribution terms still need to be checked before selecting one.

# AegisQR frontend

React + Vite + TypeScript interface for the Quishing Detection project. All frontend code lives in this folder.

## Run

Requires Node.js 20 or newer, and the backend running (see [../backend/README.md](../backend/README.md)).

```bash
npm install
npm run dev         # the real site; /api is proxied to http://127.0.0.1:8000
```

Open the URL Vite prints. The footer shows whether each model is loaded. If the backend is down, a notice says so.

Other scripts: `npm test`, `npm run lint`, `npm run build`.

For UI work without the backend, `npm run dev:mock` serves a clearly labelled demo build. It never returns real predictions.

## Status

Built and checked: URL check, QR image upload, camera capture, loading / result / error states, live model status,
3D lattice, footer and accessibility basics, unit tests for URL parsing and validation.

The QR model is included at `backend/models/qr/model.pt`; add the saved URL model files to `backend/models/url/` for URL analysis. See [../backend/models/README.md](../backend/models/README.md).

## Structure

```
src/
  api/          types.ts (contract types), client.ts (real HTTP), mock.ts (demo only), index.ts (picks one)
  components/   screens and cards
  hooks/        useScan.ts: the idle -> analyzing -> result | error flow
  utils/        urlAnatomy, validate, scanResult, lattice (the three.js scene)
docs/
  API_CONTRACT.md   request and response shapes
  ML_QUESTIONS.md   settings the model owners must confirm
```

The real backend is the default. `docs/API_CONTRACT.md` describes the requests and responses.

## Design rules

- Show only what the models actually return: verdict and score. No invented signals, domain age, or progress percentages.
- A decoded URL is shown as plain text, never as a clickable link.
- An error is never styled like a verdict.
- Reduced motion is respected (OS setting plus an in-app toggle); the 3D scene is decorative and falls back to a flat drawing.

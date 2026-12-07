# API contract

Implemented by `backend/app/main.py` and consumed by `frontend/src/api/client.ts`. If you change one, change the other and this file.

Base path: `/api`. The backend is **stateless**: it stores no inputs, no results, and no history. Uploaded images are
used only while the request is handled and are never kept (uploads over 1 MB may be spooled to a temporary file that is
deleted when the request ends).

## GET /api/health

Response `200` (always, even if a model is missing):

```json
{
  "qr":  { "loaded": true,  "name": "mobilenetv3-small", "problem": null },
  "url": { "loaded": false, "name": null, "problem": "URL model not found. Put the saved model folder contents in ..." }
}
```

The website reads this to show which models are ready.

## POST /api/analyze/url

Request: `Content-Type: application/json`

```json
{ "url": "https://example.com/login" }
```

Response `200`:

```json
{ "prediction": "benign", "confidence": 0.97, "model": "urlbert-tiny-v6-phishbd-2026" }
```

- `prediction`: `"benign"` or `"malicious"`.
- `confidence`: number from 0 to 1, the model's score for the predicted class. **Not a calibrated probability.**
- `model`: model name/version that produced the answer.

## POST /api/analyze/qr

Request: `multipart/form-data` with one file field named `image` (PNG, JPEG or WebP, max 5 MB).

Response `200`:

```json
{
  "qr":  { "prediction": "malicious", "confidence": 0.91, "model": "mobilenetv3-small" },
  "decoded_url": "https://example.com/pay",
  "url": { "prediction": "malicious", "confidence": 0.88, "model": "urlbert-tiny-v6-phishbd-2026" }
}
```

- `qr`: verdict of the QR **image** model on the picture itself.
- `decoded_url`: the web link decoded from the QR code (http/https, or a scheme-less host like `example.com/x`), or `null` if the QR code holds something else (Wi-Fi, mailto:, plain text) or none was found.
- `url`: verdict of the URL model on `decoded_url`, or `null` when `decoded_url` is `null` or the URL model is not loaded.
- The two verdicts are independent. There is no combined score.
- The visual QR prediction does not replace decoding and checking the encoded URL.

## Errors

Any non-2xx response should carry:

```json
{ "error": { "code": "UNSUPPORTED_FILE", "message": "Use a PNG, JPEG, or WebP image." } }
```

| code | meaning | typical status |
|---|---|---|
| `INVALID_INPUT` | missing or malformed input | 400 |
| `UNSUPPORTED_FILE` | wrong type, empty, or too large | 400 / 413 / 415 |
| `MODEL_UNAVAILABLE` | model not loaded or failed | 503 |
| `INTERNAL` | anything else | 500 |

`NETWORK`, `TIMEOUT` and `BAD_RESPONSE` are produced by the frontend itself, never sent by the backend.
The frontend gives up after 30 seconds.

## Backend requirements the frontend relies on

- Validate everything again on the server (type by content, size, URL length). Client checks are only for quick messages.
- Never fetch or open the submitted/decoded URL. The URL model classifies the text only.
- CORS: not needed in development (Vite proxies `/api` to `127.0.0.1:8000`). For a deployed frontend on another origin, allow that origin.

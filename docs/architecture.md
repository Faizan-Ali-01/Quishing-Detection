# System architecture

## Components

- **Frontend:** React + TypeScript + Vite user interface.
- **Backend:** FastAPI service that validates inputs, coordinates decoding and model inference, and returns the API response contract.
- **QR classifier:** MobileNetV3-Small image classifier with included state-dict weights and ImageNet preprocessing.
- **URL classifier:** URLBERT-Tiny v6 with the PhishBD 2026 classification head, loaded from local Transformers and safetensors files. A prior ONNX export remains available as an optional runtime.

## URL analysis flow

1. The frontend submits a URL string to `POST /api/analyze/url`.
2. The backend validates and trims the input.
3. The active URL predictor tokenizes the string locally with a maximum length of 256.
4. Transformers executes the local encoder and classification head.
5. The backend interprets output index 1 as phishing and applies the configured threshold.
6. The API returns the prediction, confidence score, and model name.

## QR analysis flow

1. The frontend uploads an image to `POST /api/analyze/qr`.
2. The backend validates the image and attempts to decode QR content.
3. The QR classifier analyzes the image.
4. If decoded content is a web URL, the backend also passes the URL text to URLBERT.
5. The API returns the QR verdict, decoded URL when available, and URL verdict when applicable.

## Model artifact boundaries

Training notebooks and datasets are separate from the backend inference code. The active URLBERT package contains the local encoder, tokenizer, and classification head; training checkpoints and generated tokenized datasets are not required for inference and should not be committed to the normal source repository. The legacy ONNX package is retained with its matching tokenizer and metadata.

## Important limitations

- QR labels come from folder names, and exact-duplicate removal does not remove near-duplicates or repeated QR payloads. Evaluate on independent, current data before claiming real-world effectiveness.
- The original source URL dataset was not present in the supplied Drive archive, so the training run is not fully reproducible from that archive alone.
- Recorded evaluation metrics are historical results from the supplied run, not a guarantee of current real-world performance.

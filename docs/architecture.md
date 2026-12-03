# System architecture

## Components

- **Frontend:** React + TypeScript + Vite user interface.
- **Backend:** FastAPI service that validates inputs, coordinates decoding and model inference, and returns the API response contract.
- **QR classifier:** MobileNetV3-Small image classifier. Its loader is present, but the trained QR weights were not included in the supplied archive.
- **URL classifier:** URLBERT-Tiny v6 exported to ONNX, paired with its exact tokenizer files and metadata.

## URL analysis flow

1. The frontend submits a URL string to `POST /api/analyze/url`.
2. The backend validates and trims the input.
3. The URL predictor tokenizes the string using the packaged tokenizer with the configured 64-token maximum length.
4. ONNX Runtime executes the classifier on CPU.
5. The backend interprets output index 0 as phishing and applies the configured threshold.
6. The API returns the prediction, confidence score, and model name.

## QR analysis flow

1. The frontend uploads an image to `POST /api/analyze/qr`.
2. The backend validates the image and attempts to decode QR content.
3. The QR classifier analyzes the image.
4. If decoded content is a web URL, the backend also passes the URL text to URLBERT.
5. The API returns the QR verdict, decoded URL when available, and URL verdict when applicable.

## Model artifact boundaries

Training notebooks and datasets are separate from the backend inference code. The URLBERT deployment package contains only the ONNX graph, its tokenizer, and model metadata. Training checkpoints and generated tokenized datasets are not required for inference and should not be committed to the normal source repository.

## Important limitations

- The QR model's trained weights and exact class mapping must still be supplied and verified.
- The original source URL dataset was not present in the supplied Drive archive, so the training run is not fully reproducible from that archive alone.
- Recorded evaluation metrics are historical results from the supplied run, not a guarantee of current real-world performance.

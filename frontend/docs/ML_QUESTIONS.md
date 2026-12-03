# Model settings to confirm

The backend configuration must match each model's actual training and export settings. A wrong class index or preprocessing setting can reverse or degrade predictions without causing a runtime error.

## URL model: URLBERT-Tiny v6

The supplied ONNX package metadata specifies:

| Setting | Current URLBERT value |
|---|---|
| Class 0 | Phishing |
| Class 1 | Legitimate |
| Phishing probability index | 0 |
| Maximum sequence length | 64 |
| Decision threshold | 0.5 |
| Runtime format | ONNX |
| Tokenizer | Matching `tokenizer/tokenizer.json` |

The backend reads the URL as text and does not fetch it. Do not change the tokenizer independently of the ONNX model.

## QR model: MobileNetV3-Small

The QR class mapping and preprocessing must be confirmed from the QR model's own training code and checkpoint. Do not assume its malicious class index is the same as URLBERT's. Confirm the image size, RGB conversion, normalization mean/std, output count, and malicious class index before adding the trained model.

## System pipeline

For a QR image containing a web URL, the backend first processes the QR image with the QR model and decodes its contents. If the decoded content is a web URL, it also sends that URL string to URLBERT. A QR code containing non-URL text is not passed to the URL model.

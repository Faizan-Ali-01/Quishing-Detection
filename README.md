# Quishing-Detection

A deep-learning-based cybersecurity project for detecting malicious QR codes (Quishing) and phishing URLs using MobileNetV3-Small and URLBERT-Tiny v6.

## Current model status

| Model | Status |
|---|---|
| QR image classifier | MobileNetV3-Small weights are included at `backend/models/qr/model.pt`. |
| URL classifier | URLBERT-Tiny v6 with the PhishBD 2026 head is included under `backend/models/url/`. |

QR training notebook: [Notebooks/qr/QR_Model_MobileNetV3.ipynb](Notebooks/qr/QR_Model_MobileNetV3.ipynb).

The visual QR prediction does not replace decoding and checking the encoded URL.

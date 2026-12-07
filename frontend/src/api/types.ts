// Shapes the UI works with. The wire format (snake_case JSON) is parsed in client.ts;
// the contract itself is documented in docs/API_CONTRACT.md.

export type Prediction = 'benign' | 'malicious'

export type Verdict = {
  prediction: Prediction
  /** Model output score, 0..1. Not a calibrated probability. */
  confidence: number
  /** Which model produced this, e.g. "urlbert-tiny-v6-phishbd-2026". */
  model: string
}

export type UrlScanResult = {
  kind: 'url'
  url: string
  urlVerdict: Verdict
}

export type QrScanResult = {
  kind: 'qr'
  qrVerdict: Verdict
  /** The link decoded from the QR image, or null if none could be decoded. */
  decodedUrl: string | null
  /** Result of the URL model on decodedUrl; null when nothing was decoded. */
  urlVerdict: Verdict | null
}

export type ScanResult = UrlScanResult | QrScanResult

export type ApiErrorCode =
  | 'INVALID_INPUT'
  | 'UNSUPPORTED_FILE'
  | 'MODEL_UNAVAILABLE'
  | 'NETWORK'
  | 'TIMEOUT'
  | 'BAD_RESPONSE'
  | 'INTERNAL'

export class ApiError extends Error {
  code: ApiErrorCode
  constructor(code: ApiErrorCode, message: string) {
    super(message)
    this.name = 'ApiError'
    this.code = code
  }
}

/** The only thing the UI needs from a backend. Implemented by the HTTP client and by the demo mock. */
export type Analyzer = {
  scanUrl(url: string, signal: AbortSignal): Promise<ScanResult>
  scanImage(file: File, signal: AbortSignal): Promise<ScanResult>
}

/** Verdicts with this model name come from the demo mock, never from a real model. */
export const MOCK_MODEL = 'demo-mock'

export type ModelStatus = { loaded: boolean; name: string | null; problem: string | null }
export type Health = { qr: ModelStatus; url: ModelStatus }

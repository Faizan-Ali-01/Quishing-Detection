import { MOCK_MODEL } from '../api/types'
import type { Prediction, ScanResult, Verdict } from '../api/types'

export const verdictsOf = (r: ScanResult): Verdict[] =>
  r.kind === 'url' ? [r.urlVerdict] : r.urlVerdict ? [r.qrVerdict, r.urlVerdict] : [r.qrVerdict]

/** Malicious if any model that ran said malicious. This is a display rule, not a combined score. */
export const overallOf = (r: ScanResult): Prediction =>
  verdictsOf(r).some((v) => v.prediction === 'malicious') ? 'malicious' : 'benign'

export const isMockResult = (r: ScanResult) => verdictsOf(r).some((v) => v.model === MOCK_MODEL)

export const resultNotice = (r: ScanResult, overall: Prediction): string => {
  if (r.kind === 'qr') return 'The visual QR model does not replace decoding and checking the encoded URL.'
  return overall === 'malicious'
    ? 'Do not open this link or enter any details on it.'
    : 'Benign means the model found no phishing pattern. It does not prove the destination is safe.'
}

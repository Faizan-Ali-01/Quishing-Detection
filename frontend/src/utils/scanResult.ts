import { MOCK_MODEL } from '../api/types'
import type { Prediction, ScanResult, Verdict } from '../api/types'

export const verdictsOf = (r: ScanResult): Verdict[] =>
  r.kind === 'url' ? [r.urlVerdict] : r.urlVerdict ? [r.qrVerdict, r.urlVerdict] : [r.qrVerdict]

/** Malicious if any model that ran said malicious. This is a display rule, not a combined score. */
export const overallOf = (r: ScanResult): Prediction =>
  verdictsOf(r).some((v) => v.prediction === 'malicious') ? 'malicious' : 'benign'

export const isMockResult = (r: ScanResult) => verdictsOf(r).some((v) => v.model === MOCK_MODEL)

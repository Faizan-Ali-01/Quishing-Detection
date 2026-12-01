import { ApiError, MOCK_MODEL } from './types'
import type { Analyzer, Prediction, ScanResult, Verdict } from './types'

// DEMO ONLY. Nothing here is a prediction. It exists so the interface can be built and
// reviewed before the real models are connected. Every result carries MOCK_MODEL,
// and the UI shows a "demo data" banner whenever it sees that name.

export type MockOutcome = 'auto' | Prediction | 'error'

let outcome: MockOutcome = 'auto'
export const setMockOutcome = (o: MockOutcome) => {
  outcome = o
}

const DELAY_MS = 1400

const wait = (ms: number, signal: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    const t = setTimeout(resolve, ms)
    signal.addEventListener('abort', () => {
      clearTimeout(t)
      reject(signal.reason)
    })
  })

// "auto" picks an arbitrary but repeatable answer from the input text. It is not analysis.
const pick = (seed: string): Prediction => {
  if (outcome === 'benign' || outcome === 'malicious') return outcome
  let sum = 0
  for (const ch of seed) sum += ch.charCodeAt(0)
  return sum % 2 === 0 ? 'benign' : 'malicious'
}

const verdict = (prediction: Prediction): Verdict => ({ prediction, confidence: 0.5, model: MOCK_MODEL })

const failIfRequested = () => {
  if (outcome === 'error') throw new ApiError('MODEL_UNAVAILABLE', 'Demo error: the model is not available.')
}

export const mockAnalyzer: Analyzer = {
  async scanUrl(url, signal): Promise<ScanResult> {
    await wait(DELAY_MS, signal)
    failIfRequested()
    return { kind: 'url', url, urlVerdict: verdict(pick(url)) }
  },

  async scanImage(file, signal): Promise<ScanResult> {
    await wait(DELAY_MS, signal)
    failIfRequested()
    const p = pick(file.name)
    return {
      kind: 'qr',
      qrVerdict: verdict(p),
      decodedUrl: 'https://example.com/demo-link-from-qr',
      urlVerdict: verdict(p),
    }
  },
}

import { ApiError } from './types'
import type { Analyzer, ApiErrorCode, Health, ModelStatus, ScanResult, Verdict } from './types'

const BASE = import.meta.env.VITE_API_BASE ?? '/api'
// The first request may be slow while the backend loads a model.
const TIMEOUT_MS = 30_000

const KNOWN_CODES: readonly ApiErrorCode[] = [
  'INVALID_INPUT',
  'UNSUPPORTED_FILE',
  'MODEL_UNAVAILABLE',
  'INTERNAL',
]

const isRecord = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null

const bad = (what: string) => new ApiError('BAD_RESPONSE', `The server sent an unexpected response (${what}).`)

function parseVerdict(raw: unknown): Verdict {
  if (!isRecord(raw)) throw bad('verdict missing')
  const { prediction, confidence, model } = raw
  if (prediction !== 'benign' && prediction !== 'malicious') throw bad('prediction')
  if (typeof confidence !== 'number' || !Number.isFinite(confidence) || confidence < 0 || confidence > 1) {
    throw bad('confidence')
  }
  if (typeof model !== 'string' || model === '') throw bad('model')
  return { prediction, confidence, model }
}

async function post(path: string, body: BodyInit, headers: HeadersInit, signal: AbortSignal): Promise<unknown> {
  const timeout = AbortSignal.timeout(TIMEOUT_MS)
  let res: Response
  try {
    res = await fetch(`${BASE}${path}`, {
      method: 'POST',
      body,
      headers,
      signal: AbortSignal.any([signal, timeout]),
    })
  } catch (e) {
    if (signal.aborted) throw e // user cancelled; the caller ignores this
    if (timeout.aborted) throw new ApiError('TIMEOUT', 'The server took too long to answer. Please try again.')
    throw new ApiError('NETWORK', 'Could not reach the server. Check that the backend is running.')
  }

  let payload: unknown
  try {
    payload = await res.json()
  } catch {
    if (res.ok) throw bad('not JSON')
  }

  if (!res.ok) {
    const err = isRecord(payload) && isRecord(payload.error) ? payload.error : null
    // A gateway error with none of our JSON means the backend is down (a proxy answered in its place).
    if (!err && (res.status === 502 || res.status === 503 || res.status === 504)) {
      throw new ApiError('NETWORK', 'Could not reach the server. Check that the backend is running.')
    }
    const code = KNOWN_CODES.find((c) => c === err?.code) ?? (res.status === 503 ? 'MODEL_UNAVAILABLE' : 'INTERNAL')
    const message = typeof err?.message === 'string' ? err.message : `The server returned an error (${res.status}).`
    throw new ApiError(code, message)
  }
  return payload
}

export const httpAnalyzer: Analyzer = {
  async scanUrl(url, signal): Promise<ScanResult> {
    const data = await post('/analyze/url', JSON.stringify({ url }), { 'Content-Type': 'application/json' }, signal)
    return { kind: 'url', url, urlVerdict: parseVerdict(data) }
  },

  async scanImage(file, signal): Promise<ScanResult> {
    const form = new FormData()
    form.append('image', file) // the browser sets the multipart boundary itself
    const data = await post('/analyze/qr', form, {}, signal)
    if (!isRecord(data)) throw bad('body')
    const decoded = data.decoded_url
    if (decoded !== null && typeof decoded !== 'string') throw bad('decoded_url')
    return {
      kind: 'qr',
      qrVerdict: parseVerdict(data.qr),
      decodedUrl: decoded,
      urlVerdict: data.url == null ? null : parseVerdict(data.url),
    }
  },
}

function parseModelStatus(raw: unknown): ModelStatus {
  if (!isRecord(raw) || typeof raw.loaded !== 'boolean') throw bad('health')
  return {
    loaded: raw.loaded,
    name: typeof raw.name === 'string' ? raw.name : null,
    problem: typeof raw.problem === 'string' ? raw.problem : null,
  }
}

/** Asks the backend which models are loaded. Throws if the backend cannot be reached. */
export async function fetchHealth(signal: AbortSignal): Promise<Health> {
  const res = await fetch(`${BASE}/health`, { signal: AbortSignal.any([signal, AbortSignal.timeout(5000)]) })
  if (!res.ok) throw bad(`health ${res.status}`)
  const data: unknown = await res.json()
  if (!isRecord(data)) throw bad('health body')
  return { qr: parseModelStatus(data.qr), url: parseModelStatus(data.url) }
}

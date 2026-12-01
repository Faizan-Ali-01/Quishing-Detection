import { useEffect, useRef, useState } from 'react'
import { MOCK_MODEL } from '../api'
import type { Prediction, ScanResult, Verdict } from '../api'
import { isMockResult, overallOf } from '../utils/scanResult'
import { urlAnatomy } from '../utils/urlAnatomy'
import { LatticeView } from './LatticeView'

const STYLE: Record<Prediction, { badge: string; border: string; text: string; label: string }> = {
  benign: { badge: 'bg-benign text-white', border: 'border-emerald-300', text: 'text-emerald-950', label: 'Benign' },
  malicious: { badge: 'bg-malicious text-white', border: 'border-rose-300', text: 'text-rose-950', label: 'Malicious' },
}

function headline(r: ScanResult, overall: Prediction): string {
  if (r.kind === 'url') return STYLE[overall].label
  if (!r.urlVerdict) return `Image: ${STYLE[r.qrVerdict.prediction].label.toLowerCase()}`
  return overall === 'malicious' ? 'At least one model flagged this' : 'Both models say benign'
}

function Badge({ p }: { p: Prediction }) {
  return <span className={`rounded-full px-2.5 py-0.5 font-mono text-xs font-bold uppercase tracking-wider ${STYLE[p].badge}`}>{STYLE[p].label}</span>
}

function VerdictCard({ title, verdict }: { title: string; verdict: Verdict }) {
  return (
    <article className={`glass rounded-3xl border p-5 ${STYLE[verdict.prediction].border}`}>
      <p className="label">{title}</p>
      <div className="mt-2 flex items-center gap-3">
        <Badge p={verdict.prediction} />
        {verdict.model === MOCK_MODEL && <span className="font-mono text-xs font-semibold text-notice">DEMO DATA</span>}
      </div>
      <dl className="mt-3 space-y-1 text-sm">
        <div className="flex justify-between gap-3">
          <dt className="text-ink-3">Model score</dt>
          <dd className="font-mono font-medium">{verdict.confidence.toFixed(2)}</dd>
        </div>
        <div className="flex justify-between gap-3">
          <dt className="text-ink-3">Model</dt>
          <dd className="font-mono font-medium">{verdict.model}</dd>
        </div>
      </dl>
    </article>
  )
}

function CopyButton({ text }: { text: string }) {
  const [state, setState] = useState<'idle' | 'copied' | 'failed'>('idle')
  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setState('copied')
    } catch {
      setState('failed')
    }
    setTimeout(() => setState('idle'), 1500)
  }
  return (
    <button type="button" onClick={copy} className="btn-secondary !rounded-lg !px-3 !py-1 !text-xs">
      {state === 'copied' ? 'Copied' : state === 'failed' ? 'Copy failed' : 'Copy'}
    </button>
  )
}

export function ResultView({
  result,
  source,
  reducedMotion,
  onNewScan,
}: {
  result: ScanResult
  source: string
  reducedMotion: boolean
  onNewScan: () => void
}) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => heading.current?.focus(), [])

  const overall = overallOf(result)
  const link = result.kind === 'url' ? result.url : result.decodedUrl
  const parts = link ? urlAnatomy(link) : null

  return (
    <section className="view-enter space-y-5" aria-label="Result">
      {isMockResult(result) && (
        <p role="status" className="rounded-2xl border border-amber-300 bg-amber-50 px-4 py-2 text-sm font-medium text-notice">
          Demo data. This result is not a model prediction.
        </p>
      )}

      <article className={`glass-strong rounded-3xl border p-5 sm:p-7 ${STYLE[overall].border}`}>
        <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
          <div className="flex min-w-0 items-center gap-4 sm:gap-5">
            <div className="h-24 w-24 shrink-0 overflow-hidden rounded-[20px] border border-slate-200 bg-white/85">
              <LatticeView mode={overall} reducedMotion={reducedMotion} />
            </div>
            <div className="min-w-0">
              <Badge p={overall} />
              <h2 ref={heading} tabIndex={-1} className={`mt-1.5 font-display text-2xl font-extrabold leading-tight outline-none sm:text-3xl ${STYLE[overall].text}`}>
                {headline(result, overall)}
              </h2>
              <p className="mt-1.5 max-w-2xl text-sm text-slate-700">
                {overall === 'malicious'
                  ? 'Do not open this link or enter any details on it.'
                  : 'Benign means the model found no phishing pattern. It does not prove the destination is safe.'}
              </p>
            </div>
          </div>
          <button type="button" className="btn-primary shrink-0 self-start sm:self-center" onClick={onNewScan}>
            New check
          </button>
        </div>
      </article>

      <div className={`grid gap-5 ${result.kind === 'qr' && result.urlVerdict ? 'sm:grid-cols-2' : ''}`}>
        {result.kind === 'url' ? (
          <VerdictCard title="URL model" verdict={result.urlVerdict} />
        ) : (
          <>
            <VerdictCard title="QR image model" verdict={result.qrVerdict} />
            {result.urlVerdict && <VerdictCard title="URL model (decoded link)" verdict={result.urlVerdict} />}
          </>
        )}
      </div>

      {result.kind === 'qr' && (
        <p className="text-sm text-ink-2">
          {result.urlVerdict
            ? 'The two models work independently and can disagree. Treat the link as unsafe if either one flags it.'
            : result.decodedUrl
              ? 'A link was read from the image, but the URL model did not check it. Only the image model ran.'
              : 'No web link could be read from this image, so only the image model ran.'}
        </p>
      )}

      {link && (
        <article className="glass rounded-3xl p-5 sm:p-6">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h3 className="label">{result.kind === 'qr' ? 'Link decoded from the QR code' : 'URL checked'}</h3>
            <CopyButton text={link} />
          </div>
          {/* Plain text on purpose: a link from a possibly malicious QR code must never be one click away. */}
          <code className="block break-all rounded-2xl border border-slate-200 bg-white p-3.5 font-mono text-sm">{link}</code>

          {parts && (
            <div className="mt-4 border-t border-slate-200 pt-4">
              <h3 className="label mb-2">URL anatomy</h3>
              <ul className="flex flex-wrap gap-2">
                {parts.map((p) => (
                  <li key={p.label} className="rounded-xl border border-slate-200 bg-white px-3 py-1.5">
                    <span className="label block !text-[0.7rem]">{p.label}</span>
                    <span className="break-all font-mono text-xs font-medium">{p.value}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-xs text-ink-3">Split by dots only; suffixes like .co.uk are not recognised. This is structure, not a risk rating.</p>
            </div>
          )}
        </article>
      )}

      <p className="text-xs text-ink-3">
        Input: {source}. A model score is not a guarantee that the result is correct.
      </p>
    </section>
  )
}

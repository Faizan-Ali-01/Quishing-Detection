import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'
import type { ScanKind } from '../hooks/useScan'
import { LatticeView } from './LatticeView'

/** Moves keyboard/screen-reader focus to a heading when a new view appears. */
function useFocusOnMount<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  useEffect(() => ref.current?.focus(), [])
  return ref
}

export function AnalyzingView({
  kind,
  reducedMotion,
  onCancel,
}: {
  kind: ScanKind
  reducedMotion: boolean
  onCancel: () => void
}) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <section className="view-enter mx-auto max-w-xl pt-4" aria-label="Analyzing">
      <div className="glass-strong flex flex-col items-center rounded-[28px] p-5 sm:p-7">
        <div className="h-[300px] w-full max-w-[400px] overflow-hidden rounded-2xl border border-slate-200 bg-white/60 sm:h-[340px]">
          <LatticeView mode="analyzing" reducedMotion={reducedMotion} />
        </div>
        <h2 ref={heading} tabIndex={-1} className="mt-6 font-display text-lg font-bold outline-none">
          {kind === 'url' ? 'Checking the URL…' : 'Checking the image…'}
        </h2>
        <p className="mt-1 text-sm text-ink-2" role="status">
          Waiting for the model to answer.
        </p>
        <div className="mt-4 h-1.5 w-full overflow-hidden rounded-full bg-slate-200" aria-hidden="true">
          <div className="indeterminate h-full rounded-full bg-ink" />
        </div>
        <button type="button" className="btn-secondary mt-5" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </section>
  )
}

export function ErrorView({
  message,
  code,
  onRetry,
  onBack,
}: {
  message: string
  code: string
  onRetry: () => void
  onBack: () => void
}): ReactNode {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <section className="view-enter mx-auto max-w-xl pt-4" aria-label="Error">
      <div className="glass-strong rounded-[28px] p-6 sm:p-8" role="alert">
        <p className="label">No result</p>
        <h2 ref={heading} tabIndex={-1} className="mt-1 font-display text-2xl font-extrabold outline-none">
          The check could not finish
        </h2>
        <p className="mt-2 text-sm text-ink-2">{message}</p>
        <p className="mt-1 font-mono text-xs text-ink-3">Code: {code}</p>
        <p className="mt-3 text-sm text-ink-2">This is not a verdict. Nothing was classified, so do not treat the link as safe.</p>
        <div className="mt-5 flex flex-wrap gap-3">
          <button type="button" className="btn-primary" onClick={onRetry}>
            Try again
          </button>
          <button type="button" className="btn-secondary" onClick={onBack}>
            Back
          </button>
        </div>
      </div>
    </section>
  )
}

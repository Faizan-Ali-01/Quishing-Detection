import type { HealthState } from '../hooks/useHealth'

/** Tells the user, before they try anything, when the backend or a model is not available. Renders nothing when all is well. */
export function ServiceNotice({ health }: { health: HealthState }) {
  if (health.kind === 'unreachable') {
    return (
      <p role="status" className="rounded-2xl border border-slate-300 bg-white/80 px-4 py-3 text-sm text-ink-2">
        <strong className="text-ink">Cannot reach the backend.</strong> Checks will fail until it is running. See
        backend/README.md to start it.
      </p>
    )
  }
  if (health.kind !== 'ok') return null

  const problems = [
    !health.health.qr.loaded && `QR image model: ${health.health.qr.problem ?? 'not loaded.'}`,
    !health.health.url.loaded && `URL model: ${health.health.url.problem ?? 'not loaded.'}`,
  ].filter(Boolean)
  if (problems.length === 0) return null

  return (
    <div role="status" className="rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-notice">
      <strong>A model is not loaded.</strong>
      <ul className="mt-1 list-disc space-y-0.5 pl-5">
        {problems.map((p) => (
          <li key={String(p)}>{p}</li>
        ))}
      </ul>
    </div>
  )
}

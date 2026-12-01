import { setMockOutcome } from '../api/mock'
import type { MockOutcome } from '../api/mock'

/** Shown only in demo mode (`npm run dev:mock`). Lets a reviewer force each outcome to see every state. */
export function MockBar() {
  return (
    <div className="mx-auto mt-3 flex max-w-6xl flex-wrap items-center gap-3 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-notice sm:mx-6 lg:mx-auto">
      <strong>Demo mode.</strong>
      <span>Results are not model predictions.</span>
      <label className="ml-auto flex items-center gap-2">
        Outcome
        <select
          defaultValue="auto"
          onChange={(e) => setMockOutcome(e.target.value as MockOutcome)}
          className="rounded-lg border border-amber-400 bg-white px-2 py-1 text-ink"
        >
          <option value="auto">Auto (arbitrary)</option>
          <option value="benign">Benign</option>
          <option value="malicious">Malicious</option>
          <option value="error">Error</option>
        </select>
      </label>
    </div>
  )
}

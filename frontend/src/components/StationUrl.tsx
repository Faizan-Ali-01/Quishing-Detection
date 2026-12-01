import { useId, useState } from 'react'
import type { FormEvent } from 'react'
import { validateUrl } from '../utils/validate'

export function StationUrl({ onSubmit }: { onSubmit: (url: string) => void }) {
  const [value, setValue] = useState('')
  const [error, setError] = useState<string | null>(null)
  const inputId = useId()
  const errorId = useId()

  function handle(e: FormEvent) {
    e.preventDefault()
    const problem = validateUrl(value)
    setError(problem)
    if (!problem) onSubmit(value.trim())
  }

  return (
    <article className="glass rounded-3xl p-6 sm:p-7 lg:col-span-7" aria-labelledby="url-title">
      <p className="label">Check a link</p>
      <h2 id="url-title" className="mt-1 font-display text-lg font-bold">
        Enter or paste a URL
      </h2>
      <p className="mt-1 text-sm text-ink-2">The URL model classifies the text of the link. It does not open the page.</p>

      <form onSubmit={handle} noValidate className="mt-5">
        <label htmlFor={inputId} className="sr-only">
          URL to check
        </label>
        <div className="flex flex-col gap-2.5 sm:flex-row">
          <input
            id={inputId}
            type="text"
            inputMode="url"
            autoComplete="off"
            spellCheck={false}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="https://example.com/..."
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? errorId : undefined}
            className="min-w-0 flex-1 rounded-2xl border border-slate-400 bg-white px-4 py-3 font-mono text-sm text-ink placeholder:text-slate-500 focus:border-ink"
          />
          <button type="submit" className="btn-primary shrink-0">
            Check URL
          </button>
        </div>
        {error && (
          <p id={errorId} role="alert" className="mt-2 text-sm font-medium text-malicious">
            {error}
          </p>
        )}
      </form>
    </article>
  )
}

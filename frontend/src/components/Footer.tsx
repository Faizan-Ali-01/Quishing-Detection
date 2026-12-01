import type { ModelStatus } from '../api'
import type { HealthState } from '../hooks/useHealth'

export const REPO_URL = 'https://github.com/Faizan-Ali-01/Quishing-Detection'
const YEAR = new Date().getFullYear()

function ModelRow({ role, status }: { role: string; status: ModelStatus }) {
  return (
    <li className="flex items-baseline justify-between gap-3">
      <span>
        {role}
        {status.name && <span className="ml-1 font-mono text-xs text-ink-3">{status.name}</span>}
      </span>
      <span className={`font-medium ${status.loaded ? 'text-benign' : 'text-notice'}`}>{status.loaded ? 'Ready' : 'Not loaded'}</span>
    </li>
  )
}

function Models({ health }: { health: HealthState }) {
  if (health.kind === 'ok') {
    return (
      <ul className="space-y-1.5 text-sm text-ink-2">
        <ModelRow role="QR images" status={health.health.qr} />
        <ModelRow role="URLs" status={health.health.url} />
      </ul>
    )
  }
  const text =
    health.kind === 'mock'
      ? 'Demo mode: no model runs.'
      : health.kind === 'unreachable'
        ? 'Backend not reachable.'
        : 'Checking the backend…'
  return <p className="text-sm text-ink-2">{text}</p>
}

export function Footer({ appName, health }: { appName: string; health: HealthState }) {
  return (
    <footer className="relative z-10 mt-auto border-t border-slate-300/70 bg-white/60 backdrop-blur-md">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-3">
        <section aria-labelledby="footer-about">
          <h2 id="footer-about" className="font-display text-base font-bold">
            {appName}
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-ink-2">
            A university cybersecurity project on quishing: phishing that hides behind a QR code. It checks QR code
            images and URLs with deep-learning models.
          </p>
        </section>

        <section aria-labelledby="footer-models">
          <h2 id="footer-models" className="label mb-2">
            Models
          </h2>
          <Models health={health} />
        </section>

        <section aria-labelledby="footer-project">
          <h2 id="footer-project" className="label mb-2">
            Project
          </h2>
          <a
            href={REPO_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm font-medium text-ink underline decoration-slate-400 underline-offset-4 hover:decoration-ink"
          >
            Source code on GitHub
            <span className="sr-only"> (opens in a new tab)</span>
          </a>
        </section>
      </div>

      <div className="border-t border-slate-300/70">
        <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 py-4 text-xs text-ink-3 sm:flex-row sm:justify-between sm:px-6">
          <p>Results are model outputs and can be wrong. Do not rely on them alone, and do not open a link you do not trust.</p>
          <p>
            © {YEAR} {appName} project. Built for coursework.
          </p>
        </div>
      </div>
    </footer>
  )
}

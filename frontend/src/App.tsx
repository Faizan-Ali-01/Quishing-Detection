import { useEffect, useState } from 'react'
import { USE_MOCK } from './api'
import { Footer } from './components/Footer'
import { HowItWorks } from './components/HowItWorks'
import { MockBar } from './components/MockBar'
import { ResultView } from './components/ResultView'
import { ServiceNotice } from './components/ServiceNotice'
import { StationCamera } from './components/StationCamera'
import { StationUpload } from './components/StationUpload'
import { StationUrl } from './components/StationUrl'
import { AnalyzingView, ErrorView } from './components/StatusViews'
import { useHealth } from './hooks/useHealth'
import { useScan } from './hooks/useScan'
import { overallOf } from './utils/scanResult'

const APP_NAME = 'AegisQR'

export default function App() {
  const { state, scanUrl, scanImage, retry, reset } = useScan()
  const health = useHealth(state.status === 'idle') // re-checks when the user comes back to the start screen
  const [reducedMotion, setReducedMotion] = useState(
    () => window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  )

  // The page wash and the reduced-motion rules are driven by attributes on <body>/<html>.
  useEffect(() => {
    document.documentElement.dataset.motion = reducedMotion ? 'reduced' : 'full'
  }, [reducedMotion])

  const bodyState =
    state.status === 'result' ? overallOf(state.result) : state.status === 'idle' ? 'idle' : state.status
  useEffect(() => {
    document.body.dataset.state = bodyState
  }, [bodyState])

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="btn-primary sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50">
        Skip to main content
      </a>

      <div className="ambient" aria-hidden="true">
        <div className="wash wash-a" />
        <div className="wash wash-b" />
        <div className="wash wash-c" />
      </div>

      <header className="sticky top-3 z-40 mx-auto w-full max-w-6xl px-4 pt-3 sm:px-6">
        <div className="glass flex items-center justify-between gap-3 rounded-2xl px-3.5 py-2">
          <button type="button" onClick={reset} className="flex cursor-pointer items-center gap-2.5" aria-label={`${APP_NAME}, start a new check`}>
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-ink text-white" aria-hidden="true">
              <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1">
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 3l8 3.6v5.2c0 4.9-3.3 9.2-8 10.7-4.7-1.5-8-5.8-8-10.7V6.6L12 3z" />
              </svg>
            </span>
            <span className="font-display text-[15px] font-extrabold tracking-tight">{APP_NAME}</span>
          </button>
          <button
            type="button"
            aria-pressed={reducedMotion}
            onClick={() => setReducedMotion((v) => !v)}
            className="btn-secondary !rounded-xl !px-3 !py-1.5 !text-xs"
          >
            Reduce motion: {reducedMotion ? 'on' : 'off'}
          </button>
        </div>
      </header>

      {USE_MOCK && <MockBar />}

      <main id="main" className="relative z-10 mx-auto w-full max-w-6xl flex-1 px-4 pb-16 pt-8 sm:px-6">
        {state.status === 'idle' && (
          <div className="view-enter space-y-8">
            <section aria-labelledby="hero-title" className="max-w-2xl">
              <h1 id="hero-title" className="font-display text-3xl font-extrabold leading-[1.08] tracking-tight sm:text-5xl">
                Check a QR code or link before you open it.
              </h1>
              <p className="mt-3 text-sm leading-relaxed text-ink-2 sm:text-base">
                Each input goes to its own deep-learning model, which answers benign or malicious with a score.
              </p>
            </section>
            <ServiceNotice health={health} />
            <div className="grid grid-cols-1 items-start gap-5 lg:grid-cols-12">
              <StationUrl onSubmit={scanUrl} />
              <StationCamera onCapture={(file) => scanImage(file, 'Camera photo')} />
              <StationUpload onSubmit={(file) => scanImage(file)} />
            </div>
            <HowItWorks />
          </div>
        )}

        {state.status === 'analyzing' && <AnalyzingView kind={state.kind} reducedMotion={reducedMotion} onCancel={reset} />}

        {state.status === 'result' && (
          <ResultView result={state.result} source={state.source} reducedMotion={reducedMotion} onNewScan={reset} />
        )}

        {state.status === 'error' && <ErrorView message={state.message} code={state.code} onRetry={retry} onBack={reset} />}
      </main>

      <Footer appName={APP_NAME} health={health} />
    </div>
  )
}

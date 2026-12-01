import { useEffect, useRef, useState } from 'react'
import { analyzer, ApiError } from '../api'
import type { ScanResult } from '../api'

export type ScanKind = 'url' | 'qr'

export type ScanState =
  | { status: 'idle' }
  | { status: 'analyzing'; kind: ScanKind }
  | { status: 'result'; result: ScanResult; source: string }
  | { status: 'error'; kind: ScanKind; code: string; message: string }

/** Owns the scan lifecycle: idle -> analyzing -> result | error. One scan at a time; starting a new one cancels the old. */
export function useScan() {
  const [state, setState] = useState<ScanState>({ status: 'idle' })
  const controller = useRef<AbortController | null>(null)
  const lastRun = useRef<(() => void) | null>(null)

  useEffect(() => () => controller.current?.abort(), [])

  function run(kind: ScanKind, source: string, start: (signal: AbortSignal) => Promise<ScanResult>) {
    controller.current?.abort()
    const c = new AbortController()
    controller.current = c
    lastRun.current = () => run(kind, source, start)
    setState({ status: 'analyzing', kind })

    start(c.signal).then(
      (result) => {
        if (!c.signal.aborted) setState({ status: 'result', result, source })
      },
      (e: unknown) => {
        if (c.signal.aborted) return // cancelled by the user; not an error
        const err = e instanceof ApiError ? e : new ApiError('INTERNAL', 'Something went wrong. Please try again.')
        setState({ status: 'error', kind, code: err.code, message: err.message })
      },
    )
  }

  return {
    state,
    scanUrl: (url: string) => run('url', 'URL', (s) => analyzer.scanUrl(url, s)),
    scanImage: (file: File, source = `Image (${file.name})`) => run('qr', source, (s) => analyzer.scanImage(file, s)),
    retry: () => lastRun.current?.(),
    reset: () => {
      controller.current?.abort()
      setState({ status: 'idle' })
    },
  }
}

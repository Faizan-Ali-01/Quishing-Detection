import { useEffect, useState } from 'react'
import { USE_MOCK } from '../api'
import { fetchHealth } from '../api/client'
import type { Health } from '../api'

export type HealthState =
  | { kind: 'mock' }
  | { kind: 'checking' }
  | { kind: 'unreachable' }
  | { kind: 'ok'; health: Health }

/** Which models the backend has loaded. Re-checks whenever `refreshKey` changes (e.g. when the user returns to the start screen). */
export function useHealth(refreshKey: unknown): HealthState {
  const [state, setState] = useState<HealthState>(USE_MOCK ? { kind: 'mock' } : { kind: 'checking' })

  useEffect(() => {
    if (USE_MOCK) return
    const controller = new AbortController()
    fetchHealth(controller.signal).then(
      (health) => setState({ kind: 'ok', health }),
      () => {
        if (!controller.signal.aborted) setState({ kind: 'unreachable' })
      },
    )
    return () => controller.abort()
  }, [refreshKey])

  return state
}

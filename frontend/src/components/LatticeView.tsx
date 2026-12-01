import { lazy, Suspense } from 'react'
import type { LatticeMode } from '../utils/lattice'
import { StaticQr } from './StaticQr'

// Three.js is large, so it loads on demand. The scan form works before it arrives.
const QrLattice = lazy(() => import('./QrLattice'))

export function LatticeView({ mode, reducedMotion }: { mode: LatticeMode; reducedMotion: boolean }) {
  return (
    <Suspense fallback={<StaticQr mode={mode} />}>
      <QrLattice mode={mode} reducedMotion={reducedMotion} />
    </Suspense>
  )
}

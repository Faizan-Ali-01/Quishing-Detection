import { useEffect, useRef, useState } from 'react'
import { createLattice } from '../utils/lattice'
import type { LatticeMode } from '../utils/lattice'
import { StaticQr } from './StaticQr'

type Props = { mode: LatticeMode; reducedMotion: boolean }

/** WebGL lattice. Falls back to a static QR drawing if WebGL is unavailable. Decorative: hidden from screen readers. */
export default function QrLattice({ mode, reducedMotion }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const lattice = useRef<ReturnType<typeof createLattice> | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    if (!host.current) return
    try {
      lattice.current = createLattice(host.current)
    } catch {
      // WebGL init is an external system that can fail; show the static drawing instead.
      // oxlint-disable-next-line react/set-state-in-effect
      setFailed(true)
      return
    }
    return () => {
      lattice.current?.dispose()
      lattice.current = null
    }
  }, [])

  useEffect(() => lattice.current?.setMode(mode), [mode])
  useEffect(() => lattice.current?.setReducedMotion(reducedMotion), [reducedMotion])

  if (failed) return <StaticQr mode={mode} />
  return <div ref={host} className="h-full w-full" aria-hidden="true" />
}

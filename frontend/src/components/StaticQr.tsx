import type { LatticeMode } from '../utils/lattice'

const COLOR: Record<LatticeMode, string> = {
  analyzing: '#4338ca',
  benign: '#047857',
  malicious: '#be123c',
  neutral: '#334155',
}

/** Flat QR-style drawing used while the 3D code loads, or when WebGL is unavailable. Decorative. */
export function StaticQr({ mode }: { mode: LatticeMode }) {
  return (
    <div className="flex h-full w-full items-center justify-center p-4" aria-hidden="true">
      <svg viewBox="0 0 21 21" fill="currentColor" className="h-full max-h-40 w-full max-w-40" style={{ color: COLOR[mode] }}>
        <path d="M0 0h7v7H0V0zm2 2v3h3V2H2zm12-2h7v7h-7V0zm2 2v3h3V2h-3zM0 14h7v7H0v-7zm2 2v3h3v-3H2zm9-12h2v5h-2V4zm-2 6h6v2H9v-2zm8 2h2v4h-2v-4zm-6 3h4v2h-4v-2zm-2 3h2v3H9v-3zm6 1h4v2h-4v-2z" />
      </svg>
    </div>
  )
}

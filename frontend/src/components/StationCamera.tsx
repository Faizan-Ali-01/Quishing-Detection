import { useState } from 'react'
import { CameraDialog } from './CameraDialog'

export function StationCamera({ onCapture }: { onCapture: (file: File) => void }) {
  const [open, setOpen] = useState(false)

  return (
    <article className="glass rounded-3xl p-6 sm:p-7 lg:col-span-5 lg:mt-6" aria-labelledby="camera-station-title">
      <p className="label">Scan a QR code</p>
      <h2 id="camera-station-title" className="mt-1 font-display text-lg font-bold">
        Use your camera
      </h2>
      <p className="mt-1 text-sm text-ink-2">
        Takes one still photo of a sticker or screen and checks it like an uploaded image.
      </p>
      <button type="button" className="btn-secondary mt-5 w-full" onClick={() => setOpen(true)}>
        Open camera
      </button>

      {open && (
        <CameraDialog
          onClose={() => setOpen(false)}
          onCapture={(file) => {
            setOpen(false)
            onCapture(file)
          }}
        />
      )}
    </article>
  )
}

import { useEffect, useRef, useState } from 'react'
import { validateImage } from '../utils/validate'

type Status = 'starting' | 'live' | 'error'

function describe(e: unknown): string {
  const name = e instanceof DOMException ? e.name : ''
  if (name === 'NotAllowedError') return 'Camera permission was denied. Allow camera access in your browser, or upload an image instead.'
  if (name === 'NotFoundError') return 'No camera was found on this device. Upload an image instead.'
  if (name === 'NotReadableError') return 'The camera is in use by another app. Close it and try again.'
  return 'The camera could not be started. Upload an image instead.'
}

/**
 * Modal camera preview. Takes one still photo and hands it over as an image file, which is then
 * checked exactly like an uploaded image. The camera is always switched off when this closes.
 * Uses the native <dialog>, which traps focus and closes on Escape.
 */
export function CameraDialog({ onCapture, onClose }: { onCapture: (file: File) => void; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const video = useRef<HTMLVideoElement>(null)
  const [status, setStatus] = useState<Status>('starting')
  const [message, setMessage] = useState('')

  useEffect(() => {
    dialog.current?.showModal()
    let stream: MediaStream | undefined
    let cancelled = false

    async function start() {
      if (!navigator.mediaDevices?.getUserMedia) {
        setMessage('Camera access needs a secure page (https or localhost). Upload an image instead.')
        setStatus('error')
        return
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false })
        if (cancelled || !video.current) return stream.getTracks().forEach((t) => t.stop())
        video.current.srcObject = stream
        await video.current.play()
        setStatus('live')
      } catch (e) {
        if (cancelled) return
        setMessage(describe(e))
        setStatus('error')
      }
    }
    void start()

    return () => {
      cancelled = true
      stream?.getTracks().forEach((t) => t.stop())
    }
  }, [])

  function capture() {
    const v = video.current
    if (!v || !v.videoWidth) return
    const canvas = document.createElement('canvas')
    canvas.width = v.videoWidth
    canvas.height = v.videoHeight
    canvas.getContext('2d')?.drawImage(v, 0, 0)
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setMessage('Could not capture the photo. Please try again.')
          setStatus('error')
          return
        }
        const file = new File([blob], 'camera-capture.jpg', { type: 'image/jpeg' })
        const problem = validateImage(file)
        if (problem) {
          setMessage(problem)
          setStatus('error')
          return
        }
        onCapture(file)
      },
      'image/jpeg',
      0.92,
    )
  }

  return (
    <dialog
      ref={dialog}
      onClose={onClose}
      aria-labelledby="camera-title"
      className="glass-strong m-auto w-[calc(100%-2rem)] max-w-md rounded-3xl p-6 text-ink backdrop:bg-slate-900/40 backdrop:backdrop-blur-sm"
    >
      <p className="label">Camera</p>
      <h2 id="camera-title" className="mt-1 font-display text-lg font-bold">
        Point at a QR code
      </h2>

      <div className="relative mt-4 aspect-[4/3] overflow-hidden rounded-2xl border border-slate-300 bg-slate-200">
        <video ref={video} muted playsInline className="h-full w-full object-cover" aria-label="Live camera preview" />
        {status === 'starting' && (
          <p className="absolute inset-0 flex items-center justify-center text-sm text-ink-2" role="status">
            Starting the camera…
          </p>
        )}
        {status === 'error' && (
          <p className="absolute inset-0 flex items-center justify-center p-5 text-center text-sm font-medium text-malicious" role="alert">
            {message}
          </p>
        )}
      </div>

      <p className="mt-3 text-xs text-ink-3">One photo is taken when you press Capture. The camera turns off when this closes.</p>

      <div className="mt-4 flex gap-3">
        <button type="button" className="btn-primary flex-1" disabled={status !== 'live'} onClick={capture}>
          Capture and check
        </button>
        <button type="button" className="btn-secondary" onClick={() => dialog.current?.close()}>
          Close
        </button>
      </div>
    </dialog>
  )
}

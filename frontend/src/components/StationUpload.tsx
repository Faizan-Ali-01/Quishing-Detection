import { useEffect, useId, useRef, useState } from 'react'
import type { DragEvent } from 'react'
import { ACCEPTED_IMAGE_TYPES, MAX_IMAGE_BYTES, validateImage } from '../utils/validate'

export function StationUpload({ onSubmit }: { onSubmit: (file: File) => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const errorId = useId()

  // The preview is an object URL: create it when a file is chosen, and always release it.
  const previewRef = useRef<string | null>(null)
  useEffect(() => () => {
    if (previewRef.current) URL.revokeObjectURL(previewRef.current)
  }, [])

  function choose(f: File | undefined) {
    if (!f) return
    const problem = validateImage(f)
    setError(problem)
    if (previewRef.current) URL.revokeObjectURL(previewRef.current)
    previewRef.current = problem ? null : URL.createObjectURL(f)
    setPreview(previewRef.current)
    setFile(problem ? null : f)
  }

  function onDrop(e: DragEvent) {
    e.preventDefault()
    setDragging(false)
    choose(e.dataTransfer.files[0])
  }

  return (
    <article className="glass rounded-3xl p-6 sm:p-7 lg:col-span-8 lg:col-start-2" aria-labelledby="qr-title">
      <p className="label">Check a QR code</p>
      <h2 id="qr-title" className="mt-1 font-display text-lg font-bold">
        Upload a QR code image
      </h2>
      <p className="mt-1 text-sm text-ink-2">
        PNG, JPEG or WebP, up to {MAX_IMAGE_BYTES / 1024 / 1024} MB. The image model checks the picture itself.
      </p>

      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`mt-5 flex min-h-36 flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed p-4 text-center transition-colors ${
          dragging ? 'border-ink bg-white' : 'border-slate-400 bg-white/70'
        }`}
      >
        {preview && file ? (
          <>
            <img src={preview} alt="Selected QR code" className="h-24 w-24 rounded-lg border border-slate-200 bg-white object-contain" />
            <p className="max-w-full truncate font-mono text-xs text-ink-2">{file.name}</p>
          </>
        ) : (
          <p className="text-sm text-ink-2">Drop an image here</p>
        )}
        <input
          ref={input}
          type="file"
          accept={ACCEPTED_IMAGE_TYPES.join(',')}
          className="sr-only"
          aria-label="Choose a QR code image"
          aria-describedby={error ? errorId : undefined}
          onChange={(e) => {
            choose(e.target.files?.[0])
            e.target.value = '' // allow choosing the same file again
          }}
        />
        <button type="button" className="btn-secondary" onClick={() => input.current?.click()}>
          {file ? 'Choose a different image' : 'Choose image'}
        </button>
      </div>

      {error && (
        <p id={errorId} role="alert" className="mt-2 text-sm font-medium text-malicious">
          {error}
        </p>
      )}

      <button type="button" className="btn-primary mt-4 w-full" disabled={!file} onClick={() => file && onSubmit(file)}>
        Check image
      </button>
    </article>
  )
}

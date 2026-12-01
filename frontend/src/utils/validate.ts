// Client-side checks are for a quick, clear message only. The backend must validate again.

export const MAX_URL_LENGTH = 2048
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024
export const ACCEPTED_IMAGE_TYPES = ['image/png', 'image/jpeg', 'image/webp'] as const

/** Returns an error message, or null if the text is acceptable. */
export function validateUrl(raw: string): string | null {
  const url = raw.trim()
  if (url === '') return 'Enter a URL to check.'
  if (url.length > MAX_URL_LENGTH) return `This URL is longer than ${MAX_URL_LENGTH} characters.`
  // eslint-disable-next-line no-control-regex
  if (/[\s\u0000-\u001f]/.test(url)) return 'A URL cannot contain spaces or line breaks.'

  const scheme = /^([a-z][a-z0-9+.-]*):\/\//i.exec(url)?.[1]?.toLowerCase()
  if (scheme && scheme !== 'http' && scheme !== 'https') return 'Only http and https links can be checked.'
  if (!scheme && /^(javascript|data|file|vbscript|blob):/i.test(url)) return 'Only http and https links can be checked.'
  return null
}

/** Returns an error message, or null if the file is acceptable. */
export function validateImage(file: { type: string; size: number }): string | null {
  if (!(ACCEPTED_IMAGE_TYPES as readonly string[]).includes(file.type)) return 'Use a PNG, JPEG, or WebP image.'
  if (file.size === 0) return 'This file is empty.'
  if (file.size > MAX_IMAGE_BYTES) return `The image is larger than ${MAX_IMAGE_BYTES / 1024 / 1024} MB.`
  return null
}

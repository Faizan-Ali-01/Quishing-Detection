import { describe, expect, it } from 'vitest'
import { MAX_IMAGE_BYTES, MAX_URL_LENGTH, validateImage, validateUrl } from './validate'

describe('validateUrl', () => {
  it.each(['https://example.com', 'http://example.com/a?b=1', 'example.com/path', 'example.com:8080/x'])(
    'accepts %s',
    (u) => expect(validateUrl(u)).toBeNull(),
  )

  it.each([
    ['', 'empty'],
    ['   ', 'blank'],
    ['ftp://example.com', 'other scheme'],
    ['javascript:alert(1)', 'javascript scheme'],
    ['data:text/html,hi', 'data scheme'],
    ['https://exa mple.com', 'space'],
    [`https://example.com/${'a'.repeat(MAX_URL_LENGTH)}`, 'too long'],
  ])('rejects %s (%s)', (u) => expect(validateUrl(u)).not.toBeNull())
})

describe('validateImage', () => {
  it('accepts a normal PNG', () => expect(validateImage({ type: 'image/png', size: 1000 })).toBeNull())
  it('rejects wrong type', () => expect(validateImage({ type: 'image/svg+xml', size: 1000 })).not.toBeNull())
  it('rejects empty file', () => expect(validateImage({ type: 'image/png', size: 0 })).not.toBeNull())
  it('rejects oversize file', () =>
    expect(validateImage({ type: 'image/png', size: MAX_IMAGE_BYTES + 1 })).not.toBeNull())
})

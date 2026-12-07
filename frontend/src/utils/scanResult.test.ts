import { describe, expect, it } from 'vitest'
import type { ScanResult } from '../api/types'
import { resultNotice } from './scanResult'

describe('resultNotice', () => {
  it('warns that a benign QR visual prediction does not replace URL checks', () => {
    const result: ScanResult = {
      kind: 'qr',
      qrVerdict: { prediction: 'benign', confidence: 0.9, model: 'mobilenetv3-small' },
      decodedUrl: 'https://example.com',
      urlVerdict: null,
    }

    expect(resultNotice(result, 'benign')).toBe(
      'The visual QR model does not replace decoding and checking the encoded URL.',
    )
  })

  it('keeps the existing caveat for benign URL predictions', () => {
    const result: ScanResult = {
      kind: 'url',
      url: 'https://example.com',
      urlVerdict: { prediction: 'benign', confidence: 0.9, model: 'urlbert-tiny-v6' },
    }

    expect(resultNotice(result, 'benign')).toContain('does not prove the destination is safe')
  })
})

import { describe, expect, it } from 'vitest'
import { urlAnatomy } from './urlAnatomy'

const get = (raw: string, label: string) => urlAnatomy(raw)?.find((p) => p.label === label)?.value

describe('urlAnatomy', () => {
  it('splits a full URL', () => {
    expect(urlAnatomy('https://login.example.com:8443/a/b?x=1#top')).toEqual([
      { label: 'Scheme', value: 'https://' },
      { label: 'Subdomain', value: 'login' },
      { label: 'Domain', value: 'example' },
      { label: 'TLD', value: '.com' },
      { label: 'Port', value: '8443' },
      { label: 'Path', value: '/a/b' },
      { label: 'Query', value: '?x=1' },
      { label: 'Fragment', value: '#top' },
    ])
  })

  it('handles a URL with no scheme and does not invent one', () => {
    expect(get('example.com/x', 'Scheme')).toBeUndefined()
    expect(get('example.com/x', 'Domain')).toBe('example')
  })

  it('shows user info, a common phishing trick', () => {
    expect(get('https://paypal.com@evil.example/login', 'User info')).toBe('paypal.com')
    expect(get('https://paypal.com@evil.example/login', 'Domain')).toBe('evil')
  })

  it('treats IP addresses as a host, not domain parts', () => {
    expect(get('http://192.168.0.1/admin', 'Host')).toBe('192.168.0.1')
    expect(get('http://192.168.0.1/admin', 'TLD')).toBeUndefined()
  })

  it('returns null for text that is not a URL', () => {
    expect(urlAnatomy('http://')).toBeNull()
  })
})

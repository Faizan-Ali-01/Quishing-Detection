export type UrlPart = { label: string; value: string }

const HAS_SCHEME = /^[a-z][a-z0-9+.-]*:\/\//i

/**
 * Splits a URL string into labelled parts for display. Pure string parsing: no network, no model.
 * Returns null when the text is not a parseable URL.
 *
 * ponytail: the domain/TLD split is by dots only. It does not know multi-part suffixes such as
 * ".co.uk" (there it labels "co" as the domain). Use the `psl` package if that ever matters.
 */
export function urlAnatomy(raw: string): UrlPart[] | null {
  let u: URL
  try {
    u = new URL(HAS_SCHEME.test(raw) ? raw : `https://${raw}`)
  } catch {
    return null
  }

  const parts: UrlPart[] = []
  if (HAS_SCHEME.test(raw)) parts.push({ label: 'Scheme', value: `${u.protocol}//` })
  // "user:pass@host" is a common phishing trick, so show it when present.
  if (u.username || u.password) {
    parts.push({ label: 'User info', value: u.password ? `${u.username}:${u.password}` : u.username })
  }

  const host = u.hostname
  const isIp = /^[\d.]+$/.test(host) || host.includes(':')
  const labels = host.split('.')
  if (isIp || labels.length < 2) {
    parts.push({ label: 'Host', value: host })
  } else {
    const tld = labels[labels.length - 1]
    const domain = labels[labels.length - 2]
    const sub = labels.slice(0, -2).join('.')
    if (sub) parts.push({ label: 'Subdomain', value: sub })
    parts.push({ label: 'Domain', value: domain })
    parts.push({ label: 'TLD', value: `.${tld}` })
  }

  if (u.port) parts.push({ label: 'Port', value: u.port })
  if (u.pathname && u.pathname !== '/') parts.push({ label: 'Path', value: u.pathname })
  if (u.search) parts.push({ label: 'Query', value: u.search })
  if (u.hash) parts.push({ label: 'Fragment', value: u.hash })
  return parts
}

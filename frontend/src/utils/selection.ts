/**
 * Understand what the user selected in a text or message view, so the
 * context menu can offer actions that fit it: a URL or a host can be
 * added to scope, any text can be copied or added to a payload collection.
 */

export interface SelectionInfo {
  text: string
  kind: 'url' | 'host' | 'text'
  host: string | null
}

const HOST = /^(\*\.)?(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}$/i
const IPV4 = /^(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}$/
const SCHEMES = ['http:', 'https:', 'ws:', 'wss:']

/**
 * Last labels that name files far more often than hosts, so `cert.pem` or
 * `app.js` selected in a listing is not offered as a scope target.
 */
const FILE_SUFFIXES = new Set([
  'pem', 'crt', 'key', 'txt', 'log', 'md', 'csv', 'json', 'xml', 'yml', 'yaml', 'html', 'htm', 'css', 'js', 'mjs',
  'ts', 'map', 'php', 'asp', 'aspx', 'jsp', 'py', 'rb', 'sh', 'bat', 'exe', 'dll', 'png', 'jpg', 'jpeg', 'gif', 'svg',
  'webp', 'ico', 'pdf', 'zip', 'gz', 'tar', 'bak', 'old', 'swp', 'env', 'ini', 'conf', 'cfg', 'sql', 'db', 'woff', 'woff2',
])

/**
 * Strip quotes, brackets and trailing punctuation that commonly come
 * along with a selection inside headers, JSON or prose.
 */
function tidy(text: string): string {
  return text
    .trim()
    .replace(/^["'`<(\[{]+/, '')
    .replace(/["'`>)\]},;.]+$/, '')
}

/**
 * Host part of a host-like string: lower-cased, without a port.
 */
function hostOf(value: string): string | null {
  const bare = value.toLowerCase().replace(/:\d{1,5}$/, '')

  if (IPV4.test(bare)) {
    return bare
  }

  return HOST.test(bare) && !FILE_SUFFIXES.has(bare.split('.').pop() ?? '') ? bare : null
}

/**
 * Classify a selection.
 *
 * A URL with an http(s)/ws(s) scheme yields its host; a bare domain,
 * `*.domain` wildcard or IPv4 address (optionally with a port) is a host;
 * anything else is plain text. Multi-line selections are always text.
 */
export function classifySelection(raw: string): SelectionInfo {
  const text = raw.replace(/\r\n/g, '\n')
  const candidate = tidy(text)

  if (!candidate || candidate.includes('\n') || candidate.includes(' ')) {
    return { text, kind: 'text', host: null }
  }

  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(candidate)) {
    try {
      const url = new URL(candidate)

      if (SCHEMES.includes(url.protocol) && url.hostname) {
        return { text, kind: 'url', host: url.hostname.toLowerCase().replace(/^\[|\]$/g, '') }
      }
    } catch {
      return { text, kind: 'text', host: null }
    }
  }

  const host = hostOf(candidate)

  return host ? { text, kind: 'host', host } : { text, kind: 'text', host: null }
}

/**
 * The text currently selected inside `root`: the textarea selection when
 * the event came from an editor, otherwise the document selection if it
 * lies within `root`.
 */
export function selectedText(root: HTMLElement, target: EventTarget | null): string {
  if (target instanceof HTMLTextAreaElement || target instanceof HTMLInputElement) {
    const { selectionStart, selectionEnd, value } = target

    return selectionStart !== null && selectionEnd !== null ? value.slice(selectionStart, selectionEnd) : ''
  }

  const selection = window.getSelection()

  if (!selection || selection.isCollapsed || !selection.anchorNode || !root.contains(selection.anchorNode)) {
    return ''
  }

  return selection.toString()
}

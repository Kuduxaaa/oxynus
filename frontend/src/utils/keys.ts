/**
 * Keyboard shortcuts that work in every keyboard layout. A shortcut is
 * written as the Latin character on the key (`k`, `.`); with a
 * non-Latin layout (Georgian, Russian, Greek, ...) the same physical key
 * reports another character, so a key that does not report a printable
 * ASCII character is matched by its physical position (`KeyK`, `Period`)
 * instead.
 */

const PUNCTUATION: Record<string, string> = {
  '.':  'Period',
  ',':  'Comma',
  '/':  'Slash',
  ';':  'Semicolon',
  '\'': 'Quote',
  '[':  'BracketLeft',
  ']':  'BracketRight',
  '-':  'Minus',
  '=':  'Equal',
  '`':  'Backquote',
  '\\': 'Backslash',
}

/**
 * The physical key code of a shortcut character, or null for named keys
 * (`Escape`, `Enter`, ...).
 */
export function physicalCode(key: string): string | null {
  if (/^[a-z]$/i.test(key)) {
    return `Key${key.toUpperCase()}`
  }

  if (/^[0-9]$/.test(key)) {
    return `Digit${key}`
  }

  return PUNCTUATION[key] ?? null
}

/**
 * Whether a key event is the shortcut character `key`, in any layout.
 */
export function isKey(event: Pick<KeyboardEvent, 'key' | 'code'>, key: string): boolean {
  if (event.key.toLowerCase() === key.toLowerCase()) {
    return true
  }

  const code = physicalCode(key)

  return code !== null && event.code === code && !/^[\x20-\x7e]$/.test(event.key)
}

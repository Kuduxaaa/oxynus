/**
 * Matching media types the way plugin renderers declare them: an exact
 * type (`application/json`) or a family (`text/*`), as the backend does.
 */

export function mediaMatches(pattern: string, type: string): boolean {
  const wanted = pattern.trim().toLowerCase()

  if (wanted.endsWith('/*')) {
    return type.startsWith(wanted.slice(0, -1))
  }

  return wanted === type
}

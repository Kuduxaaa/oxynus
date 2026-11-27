/**
 * Pure helpers for signature validation messages.
 */

/**
 * Summary of a valid signature: "Valid · 2 requests · 3 matchers".
 */
export function validMessage(metadata: { requests?: number; matchers?: number }): string {
  const parts = ['Valid']

  if (metadata.requests !== undefined) {
    parts.push(`${metadata.requests} ${metadata.requests === 1 ? 'request' : 'requests'}`)
  }

  if (metadata.matchers !== undefined) {
    parts.push(`${metadata.matchers} ${metadata.matchers === 1 ? 'matcher' : 'matchers'}`)
  }

  return parts.join(' · ')
}

/**
 * Backend validation errors carried by a failed save or create.
 */
export function errorsOf(error: unknown): string[] {
  const details = (error as { details?: unknown }).details

  return Array.isArray(details) ? details.map(String) : []
}

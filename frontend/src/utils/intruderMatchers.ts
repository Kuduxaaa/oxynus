/**
 * Grep matchers of the Intruder editor: defaults per kind and parsing
 * of typed values.
 */

import type { AttackMatcher } from '@/api/intruderTypes'

/**
 * A matcher of a new kind, keeping its id and negation.
 */
export function matcherOfKind(kind: AttackMatcher['kind'], previous?: AttackMatcher): AttackMatcher {
  const keep = { id: previous?.id ?? null, negate: previous?.negate ?? false }

  switch (kind) {
    case 'status':
      return { kind, values: [200], ...keep }
    case 'length':
      return { kind, min: null, max: null, ...keep }
    case 'time':
      return { kind, above_ms: 2000, ...keep }
    default:
      return { kind: 'text', part: 'body', mode: 'literal', value: 'error', case_sensitive: false, ...keep }
  }
}

/**
 * Status codes typed as "200, 302 404"; invalid entries are dropped and
 * an empty list falls back to 200.
 */
export function parseStatusList(input: string): number[] {
  const codes = [...new Set(input.split(/[\s,]+/).map(Number).filter((code) => Number.isInteger(code) && code >= 100 && code <= 599))]

  return codes.length ? codes : [200]
}

/**
 * The next free matcher id: m1, m2, ...
 */
export function nextMatcherId(matchers: AttackMatcher[]): string {
  const used = new Set(matchers.map((matcher) => matcher.id))

  let index = matchers.length + 1

  while (used.has(`m${index}`)) {
    index += 1
  }

  return `m${index}`
}

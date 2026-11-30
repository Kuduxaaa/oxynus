/**
 * CVSS vectors for findings (`docs/guides/findings.md`, "Severity
 * scoring"), mirrored from the backend (`app/core/findings/cvss.py`) so
 * the editor shows the score as you pick metrics.
 *
 * - v3.1: the base score is computed from the vector with the
 *   specification's weights, formulas and round-up.
 * - v4.0: the score is computed with the specification's macro-vector
 *   method (`cvss4.ts`); threat, environmental and supplemental metrics
 *   may follow the base metrics.
 *
 * Pure functions.
 */

export type CvssVersion = '3.1' | '4.0'

export type CvssSeverity = 'none' | 'low' | 'medium' | 'high' | 'critical'

export const V31_METRICS: Record<string, string[]> = {
  AV: ['N', 'A', 'L', 'P'],
  AC: ['L', 'H'],
  PR: ['N', 'L', 'H'],
  UI: ['N', 'R'],
  S:  ['U', 'C'],
  C:  ['H', 'L', 'N'],
  I:  ['H', 'L', 'N'],
  A:  ['H', 'L', 'N'],
}

export const V40_OPTIONAL: Record<string, string[]> = {
  E: ['X', 'A', 'P', 'U'],
  CR: ['X', 'H', 'M', 'L'],
  IR: ['X', 'H', 'M', 'L'],
  AR: ['X', 'H', 'M', 'L'],
  MAV: ['X', 'N', 'A', 'L', 'P'],
  MAC: ['X', 'L', 'H'],
  MAT: ['X', 'N', 'P'],
  MPR: ['X', 'N', 'L', 'H'],
  MUI: ['X', 'N', 'P', 'A'],
  MVC: ['X', 'H', 'L', 'N'],
  MVI: ['X', 'H', 'L', 'N'],
  MVA: ['X', 'H', 'L', 'N'],
  MSC: ['X', 'H', 'L', 'N'],
  MSI: ['X', 'S', 'H', 'L', 'N'],
  MSA: ['X', 'S', 'H', 'L', 'N'],
  S: ['X', 'N', 'P'],
  AU: ['X', 'N', 'Y'],
  R: ['X', 'A', 'U', 'I'],
  V: ['X', 'D', 'C'],
  RE: ['X', 'L', 'M', 'H'],
  U: ['X', 'Clear', 'Green', 'Amber', 'Red'],
}

export const V40_METRICS: Record<string, string[]> = {
  AV: ['N', 'A', 'L', 'P'],
  AC: ['L', 'H'],
  AT: ['N', 'P'],
  PR: ['N', 'L', 'H'],
  UI: ['N', 'P', 'A'],
  VC: ['H', 'L', 'N'],
  VI: ['H', 'L', 'N'],
  VA: ['H', 'L', 'N'],
  SC: ['H', 'L', 'N'],
  SI: ['H', 'L', 'N'],
  SA: ['H', 'L', 'N'],
}

const WEIGHTS = {
  AV: { N: 0.85, A: 0.62, L: 0.55, P: 0.2 },
  AC: { L: 0.77, H: 0.44 },
  UI: { N: 0.85, R: 0.62 },
  CIA: { H: 0.56, L: 0.22, N: 0 },
} as const

export type ParsedVector = { version: CvssVersion; metrics: Record<string, string> }

export type VectorResult = { value: ParsedVector; error: null } | { value: null; error: string }

/**
 * Parse a base vector (`CVSS:3.1/AV:N/...` or `CVSS:4.0/AV:N/...`); every
 * base metric must appear once with a valid value.
 */
export function parseVector(vector: string): VectorResult {
  const parts = vector.trim().split('/')
  const prefix = parts.shift() ?? ''
  const version = prefix === 'CVSS:3.1' ? '3.1' : prefix === 'CVSS:4.0' ? '4.0' : null

  if (!version) {
    return { value: null, error: 'A vector starts with CVSS:3.1/ or CVSS:4.0/' }
  }

  const required = version === '3.1' ? V31_METRICS : V40_METRICS
  const allowed = version === '3.1' ? required : { ...V40_METRICS, ...V40_OPTIONAL }
  const metrics: Record<string, string> = {}

  for (const part of parts) {
    const [key = '', value = '', ...rest] = part.split(':')

    if (rest.length || !(key in allowed)) {
      return { value: null, error: `${part} is not a CVSS ${version} base metric` }
    }

    if (key in metrics) {
      return { value: null, error: `${key} appears twice` }
    }

    if (!allowed[key]!.includes(value)) {
      return { value: null, error: `${key}:${value} is not a valid value` }
    }

    metrics[key] = value
  }

  const missing = Object.keys(required).filter((key) => !(key in metrics))

  return missing.length ? { value: null, error: `Missing ${missing.join(', ')}` } : { value: { version, metrics }, error: null }
}

/**
 * CVSS v3.1 round-up: the smallest number with one decimal that is
 * equal to or higher than its input, computed on integers so floating
 * point never adds a tenth.
 */
export function roundUp(value: number): number {
  const scaled = Math.round(value * 100000)

  return scaled % 10000 === 0 ? scaled / 100000 : (Math.floor(scaled / 10000) + 1) / 10
}

/**
 * The CVSS v3.1 base score of parsed v3.1 metrics.
 */
export function baseScore31(metrics: Record<string, string>): number {
  const changed = metrics.S === 'C'
  const pr = metrics.PR === 'N' ? 0.85 : metrics.PR === 'L' ? (changed ? 0.68 : 0.62) : (changed ? 0.5 : 0.27)
  const cia = (key: string) => WEIGHTS.CIA[metrics[key] as 'H' | 'L' | 'N']
  const iss = 1 - (1 - cia('C')) * (1 - cia('I')) * (1 - cia('A'))
  const impact = changed ? 7.52 * (iss - 0.029) - 3.25 * Math.pow(iss - 0.02, 15) : 6.42 * iss
  const exploitability = 8.22 * WEIGHTS.AV[metrics.AV as 'N'] * WEIGHTS.AC[metrics.AC as 'L'] * pr * WEIGHTS.UI[metrics.UI as 'N']

  if (impact <= 0) {
    return 0
  }

  return roundUp(Math.min(changed ? 1.08 * (impact + exploitability) : impact + exploitability, 10))
}

/**
 * The qualitative rating of a score (shared by v3.1 and v4.0).
 */
export function severityOf(score: number): CvssSeverity {
  if (score === 0) return 'none'
  if (score < 4) return 'low'
  if (score < 7) return 'medium'
  if (score < 9) return 'high'

  return 'critical'
}

/**
 * A vector built from chosen metrics, in the specification's order.
 */
export function vectorOf(version: CvssVersion, metrics: Record<string, string>): string {
  const order = Object.keys(version === '3.1' ? V31_METRICS : V40_METRICS)

  return [`CVSS:${version}`, ...order.filter((key) => metrics[key]).map((key) => `${key}:${metrics[key]}`)].join('/')
}

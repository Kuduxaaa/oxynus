/**
 * CVSS v4.0 scores, mirrored from the backend (`app/core/findings/cvss4.py`)
 * so the editor shows the score as metrics are picked. A port of the
 * scoring in FIRST's reference calculator (Copyright FIRST, Red Hat, and
 * contributors, BSD-2-Clause): the macro vector's score lowered by the
 * mean distance from its highest-severity vectors. Threat and
 * environmental metrics take part when given; unset ones count as the
 * worst case. Pure functions.
 */

import { CVSS4_LOOKUP } from './cvss4Table'

type Levels = Record<string, number>

const MAX_COMPOSED = {
  eq1: { 0: ['AV:N/PR:N/UI:N/'], 1: ['AV:A/PR:N/UI:N/', 'AV:N/PR:L/UI:N/', 'AV:N/PR:N/UI:P/'], 2: ['AV:P/PR:N/UI:N/', 'AV:A/PR:L/UI:P/'] } as Record<number, string[]>,
  eq2: { 0: ['AC:L/AT:N/'], 1: ['AC:H/AT:N/', 'AC:L/AT:P/'] } as Record<number, string[]>,
  eq3: {
    0: { 0: ['VC:H/VI:H/VA:H/CR:H/IR:H/AR:H/'], 1: ['VC:H/VI:H/VA:L/CR:M/IR:M/AR:H/', 'VC:H/VI:H/VA:H/CR:M/IR:M/AR:M/'] },
    1: {
      0: ['VC:L/VI:H/VA:H/CR:H/IR:H/AR:H/', 'VC:H/VI:L/VA:H/CR:H/IR:H/AR:H/'],
      1: ['VC:L/VI:H/VA:L/CR:H/IR:M/AR:H/', 'VC:L/VI:H/VA:H/CR:H/IR:M/AR:M/', 'VC:H/VI:L/VA:H/CR:M/IR:H/AR:M/', 'VC:H/VI:L/VA:L/CR:M/IR:H/AR:H/', 'VC:L/VI:L/VA:H/CR:H/IR:H/AR:M/'],
    },
    2: { 1: ['VC:L/VI:L/VA:L/CR:H/IR:H/AR:H/'] },
  } as Record<number, Record<number, string[]>>,
  eq4: { 0: ['SC:H/SI:S/SA:S/'], 1: ['SC:H/SI:H/SA:H/'], 2: ['SC:L/SI:L/SA:L/'] } as Record<number, string[]>,
  eq5: { 0: ['E:A/'], 1: ['E:P/'], 2: ['E:U/'] } as Record<number, string[]>,
}

const MAX_SEVERITY = {
  eq1: { 0: 1, 1: 4, 2: 5 } as Record<number, number>,
  eq2: { 0: 1, 1: 2 } as Record<number, number>,
  eq3eq6: { 0: { 0: 7, 1: 6 }, 1: { 0: 8, 1: 8 }, 2: { 1: 10 } } as Record<number, Record<number, number>>,
  eq4: { 0: 6, 1: 5, 2: 4 } as Record<number, number>,
}

const LEVELS: Record<string, Levels> = {
  AV: { N: 0, A: 0.1, L: 0.2, P: 0.3 },
  PR: { N: 0, L: 0.1, H: 0.2 },
  UI: { N: 0, P: 0.1, A: 0.2 },
  AC: { L: 0, H: 0.1 },
  AT: { N: 0, P: 0.1 },
  VC: { H: 0, L: 0.1, N: 0.2 },
  VI: { H: 0, L: 0.1, N: 0.2 },
  VA: { H: 0, L: 0.1, N: 0.2 },
  SC: { H: 0.1, L: 0.2, N: 0.3 },
  SI: { S: 0, H: 0.1, L: 0.2, N: 0.3 },
  SA: { S: 0, H: 0.1, L: 0.2, N: 0.3 },
  CR: { H: 0, M: 0.1, L: 0.2 },
  IR: { H: 0, M: 0.1, L: 0.2 },
  AR: { H: 0, M: 0.1, L: 0.2 },
}

const DISTANCE_METRICS = ['AV', 'PR', 'UI', 'AC', 'AT', 'VC', 'VI', 'VA', 'SC', 'SI', 'SA', 'CR', 'IR', 'AR']

/**
 * The value a metric takes in scoring: unset threat and requirement
 * metrics are the worst case; a set modified metric replaces its base.
 */
export function effective(metrics: Record<string, string>, name: string): string {
  const selected = metrics[name] ?? 'X'

  if (name === 'E' && selected === 'X') return 'A'
  if (['CR', 'IR', 'AR'].includes(name) && selected === 'X') return 'H'

  const modified = metrics[`M${name}`] ?? 'X'

  return modified !== 'X' ? modified : selected
}

/**
 * The six EQ levels of a vector, like `001100`.
 */
export function macroVector(metrics: Record<string, string>): string {
  const m = (name: string) => effective(metrics, name)

  const eq1 = m('AV') === 'N' && m('PR') === 'N' && m('UI') === 'N' ? 0 : (m('AV') === 'N' || m('PR') === 'N' || m('UI') === 'N') && m('AV') !== 'P' ? 1 : 2
  const eq2 = m('AC') === 'L' && m('AT') === 'N' ? 0 : 1
  const eq3 = m('VC') === 'H' && m('VI') === 'H' ? 0 : m('VC') === 'H' || m('VI') === 'H' || m('VA') === 'H' ? 1 : 2
  const eq4 = m('MSI') === 'S' || m('MSA') === 'S' ? 0 : m('SC') === 'H' || m('SI') === 'H' || m('SA') === 'H' ? 1 : 2
  const eq5 = ({ A: 0, P: 1, U: 2 } as Record<string, number>)[m('E')] ?? 0
  const eq6 = (m('CR') === 'H' && m('VC') === 'H') || (m('IR') === 'H' && m('VI') === 'H') || (m('AR') === 'H' && m('VA') === 'H') ? 0 : 1

  return `${eq1}${eq2}${eq3}${eq4}${eq5}${eq6}`
}

function valueIn(vector: string, name: string): string {
  for (const part of vector.replace(/\/$/, '').split('/')) {
    const [key, value] = part.split(':')

    if (key === name) return value ?? ''
  }

  return ''
}

/**
 * The CVSS v4.0 score of parsed metrics, one decimal.
 */
export function score40(metrics: Record<string, string>): number {
  if (['VC', 'VI', 'VA', 'SC', 'SI', 'SA'].every((name) => effective(metrics, name) === 'N')) return 0

  const macro = macroVector(metrics)
  const [eq1, eq2, eq3, eq4, eq5, eq6] = macro.split('').map(Number) as [number, number, number, number, number, number]
  const value = CVSS4_LOOKUP[macro]!
  const lookup = (levels: number[]): number | undefined => CVSS4_LOOKUP[levels.join('')]

  const lowerEq1 = lookup([eq1 + 1, eq2, eq3, eq4, eq5, eq6])
  const lowerEq2 = lookup([eq1, eq2 + 1, eq3, eq4, eq5, eq6])
  let lowerEq3eq6: number | undefined

  if (eq3 === 0 && eq6 === 0) {
    const left = lookup([eq1, eq2, eq3, eq4, eq5, eq6 + 1])
    const right = lookup([eq1, eq2, eq3 + 1, eq4, eq5, eq6])

    lowerEq3eq6 = left !== undefined && (right === undefined || left > right) ? left : right
  } else if (eq3 === 1 && eq6 === 0) {
    lowerEq3eq6 = lookup([eq1, eq2, eq3, eq4, eq5, eq6 + 1])
  } else if (eq6 === 1 && (eq3 === 0 || eq3 === 1)) {
    lowerEq3eq6 = lookup([eq1, eq2, eq3 + 1, eq4, eq5, eq6])
  } else {
    lowerEq3eq6 = lookup([eq1, eq2, eq3 + 1, eq4, eq5, eq6 + 1])
  }

  const lowerEq4 = lookup([eq1, eq2, eq3, eq4 + 1, eq5, eq6])
  const lowerEq5 = lookup([eq1, eq2, eq3, eq4, eq5 + 1, eq6])

  const maxes: string[] = []

  for (const a of MAX_COMPOSED.eq1[eq1]!) {
    for (const b of MAX_COMPOSED.eq2[eq2]!) {
      for (const c of MAX_COMPOSED.eq3[eq3]![eq6]!) {
        for (const d of MAX_COMPOSED.eq4[eq4]!) {
          for (const e of MAX_COMPOSED.eq5[eq5]!) maxes.push(`${a}${b}${c}${d}${e}`)
        }
      }
    }
  }

  let distances: Record<string, number> = {}

  for (const candidate of maxes) {
    distances = Object.fromEntries(DISTANCE_METRICS.map((name) => [name, LEVELS[name]![effective(metrics, name)]! - LEVELS[name]![valueIn(candidate, name)]!]))

    if (Object.values(distances).every((distance) => distance >= 0)) break
  }

  const current: Record<string, number> = {
    eq1: distances.AV! + distances.PR! + distances.UI!,
    eq2: distances.AC! + distances.AT!,
    eq3eq6: distances.VC! + distances.VI! + distances.VA! + distances.CR! + distances.IR! + distances.AR!,
    eq4: distances.SC! + distances.SI! + distances.SA!,
  }
  const depth: Record<string, number> = {
    eq1: MAX_SEVERITY.eq1[eq1]! * 0.1,
    eq2: MAX_SEVERITY.eq2[eq2]! * 0.1,
    eq3eq6: MAX_SEVERITY.eq3eq6[eq3]![eq6]! * 0.1,
    eq4: MAX_SEVERITY.eq4[eq4]! * 0.1,
  }
  const lowers: Record<string, number | undefined> = { eq1: lowerEq1, eq2: lowerEq2, eq3eq6: lowerEq3eq6, eq4: lowerEq4 }
  let total = 0
  let existing = 0

  for (const [name, lower] of Object.entries(lowers)) {
    if (lower !== undefined) {
      existing += 1
      total += (value - lower) * (current[name]! / depth[name]!)
    }
  }

  if (lowerEq5 !== undefined) existing += 1

  const score = Math.min(10, Math.max(0, value - (existing ? total / existing : 0)))

  return Math.floor(score * 10 + 0.5) / 10
}

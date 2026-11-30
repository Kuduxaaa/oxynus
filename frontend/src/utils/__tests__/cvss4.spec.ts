import { describe, expect, it } from 'vitest'
import { parseVector } from '../cvss'
import { macroVector, score40 } from '../cvss4'
import sample from './fixtures/cvss4-sample.json'

const BASE = 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N'

function score(vector: string): number {
  const parsed = parseVector(vector).value

  if (!parsed) throw new Error(vector)

  return score40(parsed.metrics)
}

describe('CVSS v4.0', () => {
  it('matches published reference scores, as the backend does', () => {
    expect(score(BASE)).toBe(9.3)
    expect(score('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H')).toBe(10)
    expect(score('CVSS:4.0/AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N')).toBe(8.5)
    expect(score('CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N')).toBe(8.7)
    expect(score('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N')).toBe(6.9)
    expect(score('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N')).toBe(0)
  })

  it('lets threat and environmental metrics move the score, and supplemental ones not', () => {
    expect(macroVector(parseVector(BASE).value!.metrics)).toBe('000200')
    expect(score(`${BASE}/E:U`)).toBeLessThan(score(`${BASE}/E:P`))
    expect(score(`${BASE}/MAV:P`)).toBeLessThan(score(BASE))
    expect(score(`${BASE}/S:P/AU:Y/R:I/V:C/RE:H/U:Red`)).toBe(score(BASE))
  })

  it('scores every sampled vector exactly as the backend', () => {
    const mismatches = Object.entries(sample as Record<string, number>).filter(([vector, expected]) => score(vector) !== expected)

    expect(Object.keys(sample).length).toBeGreaterThan(500)
    expect(mismatches).toEqual([])
  })
})

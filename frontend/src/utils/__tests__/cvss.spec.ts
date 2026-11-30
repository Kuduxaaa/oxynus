import { describe, expect, it } from 'vitest'
import { baseScore31, parseVector, roundUp, severityOf, vectorOf } from '../cvss'

function score(vector: string): number {
  const parsed = parseVector(vector)

  if (!parsed.value) throw new Error(parsed.error)

  return baseScore31(parsed.value.metrics)
}

describe('CVSS v3.1', () => {
  it.each([
    ['CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H', 9.8],
    ['CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H', 10.0],
    ['CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N', 6.1],
    ['CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H', 7.8],
    ['CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N', 5.9],
    ['CVSS:3.1/AV:P/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N', 4.6],
    ['CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N', 4.3],
    ['CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N', 0],
  ])('%s scores %s', (vector, expected) => {
    expect(score(vector)).toBe(expected)
  })

  it('rounds up on integers, as the specification requires', () => {
    expect(roundUp(4.0)).toBe(4.0)
    expect(roundUp(4.02)).toBe(4.1)
    expect(roundUp(4.000001)).toBe(4.0)
  })

  it('maps scores to ratings', () => {
    expect([0, 0.1, 3.9, 4, 6.9, 7, 8.9, 9, 10].map(severityOf)).toEqual(['none', 'low', 'low', 'medium', 'medium', 'high', 'high', 'critical', 'critical'])
  })
})

describe('vectors', () => {
  it('refuses incomplete, repeated or invalid metrics', () => {
    expect(parseVector('AV:N/AC:L').error).toMatch(/starts with/)
    expect(parseVector('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H').error).toMatch(/Missing A/)
    expect(parseVector('CVSS:3.1/AV:N/AV:L/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H').error).toMatch(/twice/)
    expect(parseVector('CVSS:3.1/AV:X/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H').error).toMatch(/AV:X/)
  })

  it('parses v4.0 base vectors without scoring them', () => {
    const parsed = parseVector('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N')

    expect(parsed.value?.version).toBe('4.0')
    expect(parseVector('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:R/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N').error).toMatch(/UI:R/)
  })

  it('builds vectors in the specification order', () => {
    expect(vectorOf('3.1', { C: 'H', AV: 'N', AC: 'L', PR: 'N', UI: 'N', S: 'U', I: 'H', A: 'H' })).toBe('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H')
  })
})

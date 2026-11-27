import { describe, expect, it } from 'vitest'
import { errorsOf, validMessage } from '../signatureValidation'

describe('validMessage', () => {
  it('summarises requests and matchers with plurals', () => {
    expect(validMessage({})).toBe('Valid')
    expect(validMessage({ requests: 1, matchers: 3 })).toBe('Valid · 1 request · 3 matchers')
    expect(validMessage({ requests: 2 })).toBe('Valid · 2 requests')
  })
})

describe('errorsOf', () => {
  it('reads backend details when they are a list', () => {
    expect(errorsOf({ details: ['bad id', 42] })).toEqual(['bad id', '42'])
    expect(errorsOf({ details: { field: 'x' } })).toEqual([])
    expect(errorsOf(new Error('x'))).toEqual([])
  })
})

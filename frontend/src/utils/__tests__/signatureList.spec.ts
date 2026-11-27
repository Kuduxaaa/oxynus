import { describe, expect, it, vi } from 'vitest'

vi.mock('@/stores/templates', () => ({ useTemplatesStore: () => ({ items: [] }) }))

const { matchesSignature } = await import('@/composables/useSignatureList')

const template = {
  id: '1', pk: 1, signature_id: 'fuzz-param-sqli', name: 'SQL Injection - Parameter Fuzzing', severity: 'medium',
  category: 'fuzzing', tags: ['sqli', 'injection'], is_active: true, execution_count: 0, success_count: 0,
  version: '1.0', author: 'Phantom', description: '', source: 'builtin',
} as const

describe('matchesSignature', () => {
  it('matches name, id and tags, ignoring case', () => {
    expect(matchesSignature(template as never, '')).toBe(true)
    expect(matchesSignature(template as never, 'sql inj')).toBe(true)
    expect(matchesSignature(template as never, 'param-sqli')).toBe(true)
    expect(matchesSignature(template as never, 'injection')).toBe(true)
    expect(matchesSignature(template as never, 'xss')).toBe(false)
  })
})

import { describe, expect, it } from 'vitest'
import {
  holdingLabel,
  isResponseOnly,
  isUrgent,
  newRule,
  normalizeRuleField,
  pathOf,
  remainingLabel,
} from '@/utils/interceptQueue'
import type { InterceptOptions } from '@/api/types'

const now = new Date('2026-01-01T00:00:00Z')

const options: InterceptOptions = {
  enabled:       true,
  requests:      true,
  responses:     false,
  in_scope_only: false,
  timeout:       300,
}

describe('intercept queue helpers', () => {
  it('shows seconds below a minute and m:ss above', () => {
    expect(remainingLabel('2026-01-01T00:00:42Z', now)).toBe('42s')
    expect(remainingLabel('2026-01-01T00:02:05Z', now)).toBe('2:05')
  })

  it('never shows a negative time', () => {
    expect(remainingLabel('2025-12-31T23:59:00Z', now)).toBe('0s')
  })

  it('marks items under thirty seconds as urgent', () => {
    expect(isUrgent('2026-01-01T00:00:29Z', now)).toBe(true)
    expect(isUrgent('2026-01-01T00:00:31Z', now)).toBe(false)
  })

  it('takes the path and query of a URL', () => {
    expect(pathOf('https://example.com/a/b?x=1')).toBe('/a/b?x=1')
    expect(pathOf('not a url')).toBe('not a url')
  })

  it('describes what is held', () => {
    expect(holdingLabel(null)).toBe('')
    expect(holdingLabel(options)).toBe('Holding requests')
    expect(holdingLabel({ ...options, responses: true, in_scope_only: true })).toBe('Holding in-scope requests and responses')
    expect(holdingLabel({ ...options, requests: false })).toBe('Nothing selected to hold')
  })

  it('knows the response-only fields', () => {
    expect(isResponseOnly('status')).toBe(true)
    expect(isResponseOnly('mime')).toBe(true)
    expect(isResponseOnly('host')).toBe(false)
  })

  it('keeps a rule valid when its field changes', () => {
    const rule = { ...newRule('r1'), field: 'status' as const, header_name: 'X-Old' }

    normalizeRuleField(rule)

    expect(rule.target).toBe('response')
    expect(rule.header_name).toBeNull()
  })

  it('keeps the header name on header rules', () => {
    const rule = { ...newRule('r2'), field: 'header' as const, header_name: 'X-Test' }

    normalizeRuleField(rule)

    expect(rule.target).toBe('request')
    expect(rule.header_name).toBe('X-Test')
  })
})

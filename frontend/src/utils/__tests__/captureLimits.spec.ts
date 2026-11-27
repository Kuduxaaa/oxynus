import { describe, expect, it } from 'vitest'
import type { CaptureSettings, RetentionPolicy } from '@/api/captureTypes'
import {
  BODY_RANGE,
  DEFAULT_BUDGET,
  MIB,
  captureInput,
  flowCount,
  formatSize,
  fromUnit,
  hasLimit,
  memoryError,
  rangeError,
  reasonLabel,
  retentionError,
  toUnit,
} from '../captureLimits'

const SETTINGS: CaptureSettings = {
  in_scope_only:          false,
  exclude_static:         false,
  rules:                  [],
  max_body_bytes:         512 * 1024,
  memory_budget_bytes:    DEFAULT_BUDGET,
  default_max_body_bytes: 512 * 1024,
  static_preset:          { extensions: [], mime_types: [], mime_prefixes: [] },
  counters:               { skipped: 0, skipped_by_reason: {}, dropped: 0, buffered_bytes: 0, budget_truncations: 0 },
}

const POLICY: RetentionPolicy = { enabled: false, interval_minutes: 10, max_flows: null, max_body_bytes: null, max_age_days: null, include_annotated: false }

describe('byte units', () => {
  it('picks the largest whole unit and converts back', () => {
    expect(toUnit(524288)).toEqual({ value: 512, unit: 'KiB' })
    expect(toUnit(128 * MIB)).toEqual({ value: 128, unit: 'MiB' })
    expect(toUnit(4 * 1024 * MIB)).toEqual({ value: 4, unit: 'GiB' })
    expect(toUnit(1536)).toEqual({ value: 1.5, unit: 'KiB' })
    expect(fromUnit(1.5, 'MiB')).toBe(1572864)
  })

  it('formats sizes', () => {
    expect(formatSize(940)).toBe('940 B')
    expect(formatSize(524288)).toBe('512 KiB')
    expect(formatSize(1.5 * MIB)).toBe('1.5 MiB')
    expect(formatSize(35645592)).toBe('34.0 MiB')
  })
})

describe('limits', () => {
  it('checks ranges and the budget against the body limit', () => {
    expect(rangeError(512, BODY_RANGE)).toBe('At least 1 KiB')
    expect(rangeError(65 * MIB, BODY_RANGE)).toBe('At most 64 MiB')
    expect(rangeError(MIB, BODY_RANGE)).toBeNull()
    expect(memoryError(8 * MIB, 4 * MIB)).toBe('The memory budget must be at least the body limit')
    expect(memoryError(MIB, 128 * MIB)).toBeNull()
  })

  it('validates retention policies', () => {
    expect(retentionError(POLICY)).toBeNull()
    expect(retentionError({ ...POLICY, interval_minutes: 0 })).toContain('1440')
    expect(retentionError({ ...POLICY, max_flows: 0 })).toContain('at least one')
    expect(retentionError({ ...POLICY, max_age_days: 40_000 })).toContain('36,500')
    expect(hasLimit(POLICY)).toBe(false)
    expect(hasLimit({ ...POLICY, max_age_days: 30 })).toBe(true)
  })
})

describe('captureInput', () => {
  it('sends defaults as null and keeps explicit values', () => {
    expect(captureInput(SETTINGS)).toMatchObject({ max_body_bytes: null, memory_budget_bytes: null })
    expect(captureInput(SETTINGS, { max_body_bytes: MIB })).toMatchObject({ max_body_bytes: MIB, memory_budget_bytes: null })
    expect(captureInput(SETTINGS, { in_scope_only: true }).in_scope_only).toBe(true)
  })
})

describe('reasonLabel', () => {
  it('names skip reasons', () => {
    expect(reasonLabel('out_of_scope')).toBe('Out of scope')
    expect(reasonLabel('something_new')).toBe('something new')
  })
})

describe('flowCount', () => {
  it('pluralises', () => {
    expect(flowCount(1)).toBe('1 flow')
    expect(flowCount(1200)).toBe(`${(1200).toLocaleString()} flows`)
  })
})

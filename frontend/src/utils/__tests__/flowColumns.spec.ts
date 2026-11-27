import { describe, expect, it } from 'vitest'
import { COLUMN_META, FLOW_ACCESSORS, shortMime } from '@/utils/flowColumns'
import { FLOW_COLUMNS } from '@/composables/useFlowTablePrefs'
import type { ProxyEntry } from '@/types'

describe('flow columns', () => {
  it('shortens MIME types to their subtype', () => {
    expect(shortMime('application/json')).toBe('json')
    expect(shortMime('text/x-csv')).toBe('csv')
    expect(shortMime('application/ld+json')).toBe('ld')
    expect(shortMime('plain')).toBe('plain')
    expect(shortMime('')).toBe('')
  })

  it('describes and reads every column', () => {
    for (const column of FLOW_COLUMNS) {
      expect(COLUMN_META[column].label).toBeTruthy()
      expect(FLOW_ACCESSORS[column]).toBeTypeOf('function')
    }
  })

  it('sorts the type column by its short form', () => {
    expect(FLOW_ACCESSORS.mime({ mime: 'image/svg+xml' } as ProxyEntry)).toBe('svg')
  })
})

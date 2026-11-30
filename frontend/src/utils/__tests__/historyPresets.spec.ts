import { describe, expect, it } from 'vitest'
import { activePreset, HISTORY_PRESETS, presetFilters } from '../historyPresets'
import { parseSearch } from '../historySearch'

const NOW = new Date('2026-11-30T15:00:00Z')

function byId(id: string) {
  return HISTORY_PRESETS.find((item) => item.id === id)!
}

describe('history presets', () => {
  it('uses only filters the search language understands', () => {
    for (const item of HISTORY_PRESETS) {
      const terms = parseSearch(presetFilters(item, NOW).search)

      expect(terms.text, item.id).toBeNull()
    }
  })

  it('dates the today preset and recognises the current preset', () => {
    const today = presetFilters(byId('today'), NOW)

    expect(today.search).toBe('since:2026-11-30')
    expect(activePreset(today, NOW)?.id).toBe('today')
    expect(activePreset(presetFilters(byId('errors')), NOW)?.id).toBe('errors')
    expect(activePreset({ search: 'type:json login', methods: new Set(), statuses: new Set() }, NOW)).toBeNull()
  })
})

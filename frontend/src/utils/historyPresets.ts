/**
 * Quick filter presets of the HTTP history: common questions answered
 * with the filters and search language that already exist, so a preset
 * is evaluated on the server and can be saved as a view like any other
 * filter. Applying one replaces the search, method and status filters.
 * Pure data and functions.
 */

import type { StatusClass } from '@/utils/historyQuery'

export interface HistoryPreset {
  id:       string
  label:    string
  search:   string
  methods:  string[]
  statuses: StatusClass[]
}

export interface PresetFilters {
  search:   string
  methods:  Set<string>
  statuses: Set<StatusClass>
}

function preset(id: string, label: string, search = '', methods: string[] = [], statuses: StatusClass[] = []): HistoryPreset {
  return { id, label, search, methods, statuses }
}

/**
 * The presets, in menu order. `today` is filled in when applied.
 */
export const HISTORY_PRESETS: HistoryPreset[] = [
  preset('errors',   'Client and server errors', '', [], ['4', '5']),
  preset('writes',   'Requests that change state', '', ['POST', 'PUT', 'PATCH', 'DELETE']),
  preset('json',     'JSON responses', 'type:json'),
  preset('html',     'HTML pages', 'type:html'),
  preset('scripts',  'Scripts', 'type:javascript'),
  preset('today',    'Captured today', 'since:today'),
  preset('browser',  'Browser traffic', 'source:browser'),
  preset('repeater', 'Sent from Repeater', 'source:repeater'),
  preset('intruder', 'Sent by Intruder', 'source:intruder'),
]

/**
 * The filters a preset sets; `now` dates the `today` preset (UTC day,
 * as `since:` reads dates).
 */
export function presetFilters(item: HistoryPreset, now: Date = new Date()): PresetFilters {
  return {
    search:   item.search.replace('since:today', `since:${now.toISOString().slice(0, 10)}`),
    methods:  new Set(item.methods),
    statuses: new Set(item.statuses),
  }
}

/**
 * The preset the current filters match exactly, if any.
 */
export function activePreset(current: PresetFilters, now: Date = new Date()): HistoryPreset | null {
  const same = (a: Set<string>, b: Set<string>) => a.size === b.size && [...a].every((value) => b.has(value))

  return HISTORY_PRESETS.find((item) => {
    const wanted = presetFilters(item, now)

    return wanted.search === current.search.trim() && same(wanted.methods, current.methods) && same(wanted.statuses, current.statuses)
  }) ?? null
}

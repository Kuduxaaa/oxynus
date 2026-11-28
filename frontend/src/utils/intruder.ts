/**
 * Pure helpers for Intruder templates and estimates (result queries and
 * exports are in `intruderQuery.ts`).
 *
 * Template rules match the backend (`docs/guides/intruder.md`): a position is
 * the text between two `§`, which is its base value; `§§` is an empty
 * insertion point; `\§` is a literal `§`. Backslashes are literal except
 * in a run that ends at a `§`, where `\\` is one backslash and an odd one
 * left over escapes the `§`.
 */

import type { AttackEstimate, AttackStrategy } from '@/api/intruderTypes'

export const MARKER = '§'

export interface TemplatePosition {
  name:  string
  start: number
  end:   number
  base:  string
}

export interface TemplateSegment {
  text: string
  kind: 'plain' | 'marker' | 'value'
}

export interface TemplateScan {
  segments:  TemplateSegment[]
  positions: TemplatePosition[]
  open:      boolean
}

/**
 * Whether the `§` at `index` is escaped by the backslashes before it.
 */
function escaped(text: string, index: number): boolean {
  let run = 0

  for (let cursor = index - 1; cursor >= 0 && text[cursor] === '\\'; cursor -= 1) {
    run += 1
  }

  return run % 2 === 1
}

/**
 * Indexes of the unescaped markers in a template.
 */
export function markerIndexes(text: string): number[] {
  const indexes: number[] = []

  for (let index = text.indexOf(MARKER); index >= 0; index = text.indexOf(MARKER, index + 1)) {
    if (!escaped(text, index)) {
      indexes.push(index)
    }
  }

  return indexes
}

/**
 * Turn the escapes of a template fragment into the literal text it sends.
 */
export function unescapeFragment(fragment: string): string {
  return fragment.replace(/(\\+)§/g, (_match, run: string) => `${'\\'.repeat(Math.floor(run.length / 2))}${run.length % 2 ? MARKER : ''}`)
}

/**
 * Split a template into plain text, markers and position values, with
 * each position's character span in the template. An unmatched last
 * marker leaves `open` set.
 */
export function scanTemplate(text: string): TemplateScan {
  const markers = markerIndexes(text)
  const segments: TemplateSegment[] = []
  const positions: TemplatePosition[] = []

  let cursor = 0

  for (let pair = 0; pair + 1 < markers.length; pair += 2) {
    const open = markers[pair]!
    const close = markers[pair + 1]!

    if (open > cursor) {
      segments.push({ text: text.slice(cursor, open), kind: 'plain' })
    }

    segments.push({ text: MARKER, kind: 'marker' })

    if (close > open + 1) {
      segments.push({ text: text.slice(open + 1, close), kind: 'value' })
    }

    segments.push({ text: MARKER, kind: 'marker' })
    positions.push({ name: String(positions.length + 1), start: open, end: close + 1, base: unescapeFragment(text.slice(open + 1, close)) })

    cursor = close + 1
  }

  if (cursor < text.length) {
    segments.push({ text: text.slice(cursor), kind: 'plain' })
  }

  return { segments, positions, open: markers.length % 2 === 1 }
}

/**
 * Escape a raw request so every `§` and the backslashes before it are
 * sent as written.
 */
export function escapeTemplate(raw: string): string {
  return raw.replace(/(\\*)§/g, (_match, run: string) => `${run}${run}\\${MARKER}`)
}

/**
 * A run of backslashes at the end of `text`, doubled so a marker placed
 * after it is not escaped and the backslashes still send as written.
 */
function guardTrailingRun(text: string): string {
  const run = /\\+$/.exec(text)?.[0] ?? ''

  return run ? `${text}${run}` : text
}

/**
 * Wrap the characters `start`..`end` of a template in markers.
 *
 * Refused when the selection touches an existing position or marker.
 * Backslashes before a new marker are doubled so they keep sending as
 * written. An empty selection inserts an empty insertion point.
 */
export function markSelection(text: string, start: number, end: number): { text: string; caret: number } | { error: string } {
  const from = Math.min(start, end)
  const to = Math.max(start, end)
  const inside = scanTemplate(text).positions.find((position) => from < position.end && to > position.start)

  if (inside || markerIndexes(text.slice(from, to)).length) {
    return { error: 'The selection overlaps a position' }
  }

  const before = guardTrailingRun(text.slice(0, from))
  const value = guardTrailingRun(text.slice(from, to))
  const next = `${before}${MARKER}${value}${MARKER}${text.slice(to)}`

  return { text: next, caret: before.length + value.length + 2 }
}

/**
 * Remove every position marker, keeping the base values in place.
 */
export function clearMarkers(text: string): string {
  const markers = new Set(markerIndexes(text))

  return [...text].filter((_char, index) => !markers.has(index)).join('')
}

export const STRATEGIES: { value: AttackStrategy; label: string; text: string }[] = [
  { value: 'sniper',        label: 'Sniper',        text: 'One position at a time; the others keep their base value.' },
  { value: 'battering_ram', label: 'Battering ram', text: 'The same payload in every position at once.' },
  { value: 'pitchfork',     label: 'Pitchfork',     text: 'One set per position, stepped together; stops at the shortest set.' },
  { value: 'cluster_bomb',  label: 'Cluster bomb',  text: 'Every combination of the sets; position 1 changes fastest.' },
]

/**
 * Whether a strategy feeds every position from one shared set.
 */
export function sharedSet(strategy: AttackStrategy): boolean {
  return strategy === 'sniper' || strategy === 'battering_ram'
}

/**
 * "4 min 10 s", "12 s", "< 1 s".
 */
export function formatSeconds(seconds: number): string {
  if (seconds < 1) {
    return '< 1 s'
  }

  if (seconds < 60) {
    return `${Math.round(seconds)} s`
  }

  const minutes = Math.floor(seconds / 60)

  if (minutes < 60) {
    return `${minutes} min ${Math.round(seconds % 60)} s`
  }

  return `${Math.floor(minutes / 60)} h ${minutes % 60} min`
}

/**
 * One line describing an estimate.
 */
export function estimateLine(estimate: AttackEstimate): string {
  const requests = `${estimate.total.toLocaleString()} ${estimate.total === 1 ? 'request' : 'requests'}`

  return estimate.total ? `${requests} · about ${formatSeconds(estimate.seconds)}` : 'No requests yet'
}

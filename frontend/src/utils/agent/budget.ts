/**
 * Token budget words for the Agent page: used against a limit, compact
 * (`12.4k / 200k today · 3.1k / 50k here`), and how close it is. Only
 * the budgets that are set are shown. Pure functions.
 */

export function compact(tokens: number): string {
  const short = (value: number, unit: string): string => `${value.toFixed(value >= 100 ? 0 : 1).replace(/\.0$/, '')}${unit}`

  if (tokens >= 1_000_000) return short(tokens / 1_000_000, 'M')
  if (tokens >= 1_000) return short(tokens / 1_000, 'k')

  return String(tokens)
}

export function budgetLine(today: number, daily: number | null, spent: number, perConversation: number | null): string | null {
  const parts = [
    daily ? `${compact(today)} / ${compact(daily)} today` : null,
    perConversation ? `${compact(spent)} / ${compact(perConversation)} here` : null,
  ].filter(Boolean)

  return parts.length ? parts.join(' · ') : null
}

/**
 * `is-over` at or past a limit, `is-near` past 80% of one, else empty.
 */
export function budgetTone(today: number, daily: number | null, spent: number, perConversation: number | null): string {
  const ratios = [daily ? today / daily : 0, perConversation ? spent / perConversation : 0]
  const highest = Math.max(...ratios)

  return highest >= 1 ? 'is-over' : highest >= 0.8 ? 'is-near' : ''
}

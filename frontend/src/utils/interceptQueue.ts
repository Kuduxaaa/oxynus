/**
 * Pure helpers for the Intercept pane: the time left on a held item, the
 * path shown in the queue, the sentence describing what is held, and the
 * vocabulary of intercept rules.
 */

import type { InterceptOptions, InterceptRule, InterceptRuleField, InterceptRuleOperator } from '@/api/types'

export interface RuleFieldOption {
  value:         InterceptRuleField
  label:         string
  responseOnly?: boolean
}

export interface RuleOperatorOption {
  value: InterceptRuleOperator
  label: string
}

export const RULE_FIELDS: RuleFieldOption[] = [
  { value: 'host',   label: 'Host' },
  { value: 'method', label: 'Method' },
  { value: 'path',   label: 'Path' },
  { value: 'query',  label: 'Query' },
  { value: 'url',    label: 'URL' },
  { value: 'header', label: 'Header' },
  { value: 'body',   label: 'Body' },
  { value: 'status', label: 'Status', responseOnly: true },
  { value: 'mime',   label: 'Type',   responseOnly: true },
]

export const RULE_OPERATORS: RuleOperatorOption[] = [
  { value: 'contains',    label: 'contains' },
  { value: 'equals',      label: 'equals' },
  { value: 'starts_with', label: 'starts with' },
  { value: 'ends_with',   label: 'ends with' },
  { value: 'wildcard',    label: 'matches wildcard' },
  { value: 'regex',       label: 'matches regex' },
]

const URGENT_MS = 30_000

/**
 * Seconds left before the backend forwards a held item, as `m:ss` from a
 * minute up and `Ns` below it. Never negative.
 */
export function remainingLabel(expiresAt: string, now: Date): string {
  const seconds = Math.max(0, Math.round((new Date(expiresAt).getTime() - now.getTime()) / 1000))

  return seconds >= 60 ? `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}` : `${seconds}s`
}

/**
 * Whether a held item is less than thirty seconds from being forwarded.
 */
export function isUrgent(expiresAt: string, now: Date): boolean {
  return new Date(expiresAt).getTime() - now.getTime() < URGENT_MS
}

/**
 * Path and query of a URL, or the text unchanged when it does not parse.
 */
export function pathOf(url: string): string {
  try {
    const parsed = new URL(url)

    return `${parsed.pathname}${parsed.search}`
  } catch {
    return url
  }
}

/**
 * Sentence describing what interception currently holds.
 */
export function holdingLabel(options: InterceptOptions | null): string {
  if (!options) {
    return ''
  }

  const kinds = [options.requests && 'requests', options.responses && 'responses'].filter(Boolean).join(' and ')
  const scope = options.in_scope_only ? 'in-scope ' : ''

  return kinds ? `Holding ${scope}${kinds}` : 'Nothing selected to hold'
}

/**
 * Whether a rule field only exists on responses.
 */
export function isResponseOnly(field: InterceptRuleField): boolean {
  return Boolean(RULE_FIELDS.find((option) => option.value === field)?.responseOnly)
}

/**
 * A fresh rule: hold requests whose host contains an empty value.
 */
export function newRule(id: string): InterceptRule {
  return {
    id,
    enabled:     true,
    action:      'include',
    target:      'request',
    field:       'host',
    header_name: null,
    operator:    'contains',
    value:       '',
    negate:      false,
    note:        null,
  }
}

/**
 * Keep a rule valid after its field changed: response-only fields force
 * the response target, and the header name only exists for header rules.
 */
export function normalizeRuleField(rule: InterceptRule): void {
  if (isResponseOnly(rule.field)) {
    rule.target = 'response'
  }

  if (rule.field !== 'header') {
    rule.header_name = null
  }
}

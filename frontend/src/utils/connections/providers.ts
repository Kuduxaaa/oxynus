/**
 * Pure helpers of the AI providers settings: form defaults from a
 * preset, the host and port a local provider authorises, the status line
 * of the last test, token and cost formatting (actual usage and
 * estimates never mixed), and the grants that can be allowed without
 * asking.
 */

import type { Grants } from '@/api/connectionsTypes'
import type { LastTest, Provider, ProviderPreset } from '@/api/providerTypes'

export interface Endpoint {
  scheme: string
  host:   string
  port:   number
}

export interface ProviderDraft {
  kind:               ProviderPreset['kind']
  displayName:        string
  baseUrl:            string
  mode:               'remote' | 'local'
  model:              string
  secret:             string
  contextLimit:       string
  maxOutput:          string
  timeout:            string
  priceIn:            string
  priceOut:           string
  budgetConversation: string
  budgetDaily:        string
}

const DEFAULT_PORTS: Record<string, number> = { 'http:': 80, 'https:': 443 }

const TEST_TEXT: Record<string, string> = {
  auth:             'The provider refused the credential',
  rate_limit:       'Rate limited by the provider',
  unavailable:      'Could not reach the provider',
  invalid_model:    'Unknown model',
  context_exceeded: 'Context exceeded',
  interrupted:      'The connection was interrupted',
  bad_request:      'The provider refused the request',
  egress_refused:   'Blocked by the egress guard',
}

/**
 * The host and port of a URL, or null when it is not a full http(s) URL.
 */
export function endpointOf(url: string): Endpoint | null {
  try {
    const parsed = new URL(url.trim())

    if (!(parsed.protocol in DEFAULT_PORTS) || !parsed.hostname) {
      return null
    }

    return {
      scheme: parsed.protocol.replace(':', ''),
      host:   parsed.hostname.replace(/^\[|\]$/g, '').toLowerCase(),
      port:   parsed.port ? Number(parsed.port) : DEFAULT_PORTS[parsed.protocol]!,
    }
  } catch {
    return null
  }
}

/**
 * A new provider's fields from its preset.
 */
export function draftFrom(preset: ProviderPreset): ProviderDraft {
  return {
    kind:               preset.kind,
    displayName:        preset.label,
    baseUrl:            preset.base_url,
    mode:               preset.mode,
    model:              '',
    secret:             '',
    contextLimit:       '',
    maxOutput:          '2048',
    timeout:            '60',
    priceIn:            '',
    priceOut:           '',
    budgetConversation: '',
    budgetDaily:        '',
  }
}

/**
 * The fields of an existing provider (never its credential).
 */
export function draftOf(provider: Provider): ProviderDraft {
  const text = (value: number | null) => (value === null || value === undefined ? '' : String(value))

  return {
    kind:               provider.kind,
    displayName:        provider.display_name,
    baseUrl:            provider.base_url,
    mode:               provider.mode,
    model:              provider.model ?? '',
    secret:             '',
    contextLimit:       text(provider.context_limit),
    maxOutput:          String(provider.max_output_tokens),
    timeout:            String(provider.timeout_seconds),
    priceIn:            text(provider.price_input_per_mtok),
    priceOut:           text(provider.price_output_per_mtok),
    budgetConversation: text(provider.budget_conversation_tokens),
    budgetDaily:        text(provider.budget_daily_tokens),
  }
}

/**
 * A number field as a value: blank is null, anything else must parse.
 */
export function numberOrNull(value: string): number | null {
  const trimmed = value.trim()

  return trimmed === '' || Number.isNaN(Number(trimmed)) ? null : Number(trimmed)
}

/**
 * What is wrong with a draft, if anything.
 */
export function draftProblem(draft: ProviderDraft, confirmed: boolean, needsSecret: boolean, editing: boolean): string | null {
  const endpoint = endpointOf(draft.baseUrl)

  if (!draft.displayName.trim()) {
    return 'Name the provider'
  }

  if (!endpoint) {
    return 'Enter a full http(s) base URL'
  }

  if (draft.mode === 'remote' && endpoint.scheme !== 'https') {
    return 'Remote providers use https'
  }

  if (draft.mode === 'local' && !confirmed) {
    return `Confirm ${endpoint.host}:${endpoint.port}`
  }

  if (needsSecret && !editing && !draft.secret.trim()) {
    return 'Paste the API key'
  }

  return null
}

/**
 * The status of the last connection test, in words, with a tone.
 */
export function testLine(test: LastTest): { text: string; tone: 'ok' | 'fail' | 'idle' } {
  if (test.ok === null || test.ok === undefined) {
    return { text: 'Not tested yet', tone: 'idle' }
  }

  if (test.ok) {
    return { text: 'Connected', tone: 'ok' }
  }

  return { text: TEST_TEXT[test.code ?? ''] ?? 'Test failed', tone: 'fail' }
}

/**
 * A friendly reason for a failure code.
 */
export function failureText(code: string | null): string {
  return TEST_TEXT[code ?? ''] ?? 'Test failed'
}

/**
 * Tokens, compact (`12.4k`).
 */
export function formatTokens(value: number): string {
  if (value >= 1_000_000) {
    return `${(value / 1_000_000).toFixed(1)}M`
  }

  return value >= 10_000 ? `${(value / 1000).toFixed(1)}k` : String(value)
}

/**
 * An estimated cost, marked as one; a dash without pricing.
 */
export function formatEstimate(value: number | null): string {
  if (value === null || value === undefined) {
    return '—'
  }

  return value < 0.01 ? `≈ $${value.toFixed(4)}` : `≈ $${value.toFixed(2)}`
}

/**
 * The granted actions that can be allowed without asking: never reads,
 * never the Bridge plumbing Phantom runs for the provider itself.
 */
export function askingGrants(grants: Grants): string[] {
  return Object.entries(grants)
    .filter(([resource]) => resource !== 'bridge')
    .flatMap(([resource, actions]) => actions.filter((action) => action !== 'read').map((action) => `${resource}.${action}`))
    .sort()
}

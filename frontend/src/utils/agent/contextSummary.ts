/**
 * The "Sees:" line of the agent panel: what the published workspace
 * context tells an agent, in a few words ("History · request #812 · 3
 * selected · filter host=api.example.com").
 */

import type { WorkspaceContext } from '@/api/bridgeTypes'
import { kindName } from './refs'

const PAGE_LABELS: Record<string, string> = {
  'proxy/history':    'History',
  'proxy/intercept':  'Intercept',
  'proxy/repeater':   'Repeater',
  'proxy/intruder':   'Intruder',
  'proxy/comparer':   'Comparer',
  'proxy/decoder':    'Decoder',
  'proxy/websockets': 'WebSockets',
  'proxy/timeline':   'Timeline',
  'proxy/settings':   'Proxy settings',
  'proxy/rules':      'Match rules',
  vaults:             'Vaults',
  targets:            'Targets',
  findings:           'Findings',
  scans:              'Scans',
  signatures:         'Signatures',
  payloads:           'Payloads',
  notes:              'Notes',
  reports:            'Reports',
  settings:           'Settings',
  agent:              'Agent',
  tags:               'Tag',
}

/**
 * Name of the page a context describes.
 */
export function pageLabel(context: WorkspaceContext): string {
  const page = context.page ?? ''

  return PAGE_LABELS[page] ?? PAGE_LABELS[context.module ?? ''] ?? (page.split('/').pop() || 'Phantom')
}

function shorten(value: string, limit = 32): string {
  return value.length > limit ? `${value.slice(0, limit - 1)}…` : value
}

/**
 * The pieces of the "Sees" line, most important first.
 */
export function contextPieces(context: WorkspaceContext): string[] {
  const pieces = [pageLabel(context)]
  const open = context.open?.[0]

  if (open) {
    pieces.push(`${kindName(open.kind).toLowerCase()} #${open.id}`)
  }

  const selected = context.selection?.refs.length ?? 0

  if (selected > 1 || (selected === 1 && context.selection?.refs[0]?.id !== open?.id)) {
    pieces.push(`${selected} selected`)
  }

  if (context.selection?.text) {
    pieces.push(`${context.selection.text.text.length} characters selected`)
  }

  const filters = Object.entries(context.filters ?? {}).filter(([, value]) => value !== null && value !== '' && !(Array.isArray(value) && !value.length))

  for (const [key, value] of filters.slice(0, 2)) {
    pieces.push(`filter ${key}=${shorten(Array.isArray(value) ? value.join(',') : String(value))}`)
  }

  if (filters.length > 2) {
    pieces.push(`${filters.length - 2} more filters`)
  }

  if (!open && context.visible?.items.length) {
    pieces.push(`${context.visible.total ?? context.visible.items.length} rows`)
  }

  return pieces
}

/**
 * Whether the context names only the Agent page itself, with nothing
 * open, selected or filtered: a "Sees Agent" line would say nothing.
 */
export function seesOnlyAgent(context: WorkspaceContext): boolean {
  const pieces = contextPieces(context)

  return pieces.length === 1 && pieces[0] === PAGE_LABELS.agent
}

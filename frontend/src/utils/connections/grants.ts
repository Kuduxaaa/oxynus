/**
 * Grant matrix helpers: labels, toggling an action, matching a preset and
 * a short summary for lists. Grants are `{resource: [actions]}`, the same
 * shape the backend stores; only applicable actions can be granted.
 */

import type { Grants, Preset } from '@/api/connectionsTypes'

export const RESOURCES = [
  'vault_meta', 'http_evidence', 'notes', 'files', 'findings', 'payloads',
  'payloads_global', 'reports', 'workspace', 'sensitive', 'testing', 'bridge',
] as const

export const ACTIONS = ['read', 'create', 'update', 'delete', 'export', 'execute'] as const

export type ResourceKey = (typeof RESOURCES)[number]

export const RESOURCE_LABELS: Record<ResourceKey, { label: string; hint: string }> = {
  vault_meta:      { label: 'Vault metadata',  hint: 'Vaults, scope (read only), targets, scans' },
  http_evidence:   { label: 'HTTP evidence',   hint: 'Proxy history, bodies, WebSocket frames, HAR' },
  notes:           { label: 'Notes',           hint: 'Research notes, folders, revisions' },
  files:           { label: 'Files',           hint: 'Vault files (arrives with Vault Files)' },
  findings:        { label: 'Findings',        hint: 'Findings and their evidence' },
  payloads:        { label: 'Payloads',        hint: "The vault's payload collections" },
  payloads_global: { label: 'Global payloads', hint: 'The library shared by every vault' },
  reports:         { label: 'Reports',         hint: 'Drafting, comments, validation, preview' },
  workspace:       { label: 'Workspace',       hint: 'Tags, bookmarks, views, Repeater tabs, comparisons, assets' },
  sensitive:       { label: 'Sensitive data',  hint: 'Unmasked secrets, when your redaction policy allows' },
  testing:         { label: 'Active testing',  hint: 'Replay, Repeater send, intercept, scans, Intruder' },
  bridge:          { label: 'Agent Bridge',    hint: 'Conversations, messages, tasks (later phase)' },
}

/**
 * Normalised copy: resources and actions in canonical order, empty
 * resources dropped.
 */
export function normalize(grants: Grants): Grants {
  const result: Grants = {}

  for (const resource of RESOURCES) {
    const actions = ACTIONS.filter((action) => grants[resource]?.includes(action))

    if (actions.length) {
      result[resource] = [...actions]
    }
  }

  return result
}

/**
 * Whether a grant set allows an action on a resource.
 */
export function allows(grants: Grants, resource: string, action: string): boolean {
  return grants[resource]?.includes(action) ?? false
}

/**
 * Grants with one action switched on or off. Granting a change also
 * grants `read` (a write you cannot see makes no sense); removing `read`
 * removes every action on that resource.
 */
export function toggle(grants: Grants, applicable: Grants, resource: string, action: string): Grants {
  if (!applicable[resource]?.includes(action)) {
    return normalize(grants)
  }

  const current = new Set(grants[resource] ?? [])

  if (current.has(action)) {
    if (action === 'read') {
      current.clear()
    } else {
      current.delete(action)
    }
  } else {
    current.add(action)

    if (applicable[resource].includes('read')) {
      current.add('read')
    }
  }

  return normalize({ ...grants, [resource]: [...current] })
}

/**
 * Whether two grant sets allow the same actions.
 */
export function sameGrants(left: Grants, right: Grants): boolean {
  return JSON.stringify(normalize(left)) === JSON.stringify(normalize(right))
}

/**
 * The preset whose grants equal these, if any.
 */
export function matchPreset(grants: Grants, presets: Preset[]): Preset | null {
  return presets.find((preset) => sameGrants(preset.grants, grants)) ?? null
}

/**
 * A short description: the preset name, else "Custom" with counts and
 * the notable grants (testing, secrets, deletes).
 */
export function summarize(grants: Grants, presets: Preset[]): string {
  const preset = matchPreset(grants, presets)

  if (preset) {
    return preset.label
  }

  const normal = normalize(grants)
  const count = Object.values(normal).reduce((total, actions) => total + actions.length, 0)

  if (!count) {
    return 'No access'
  }

  const notable = [
    allows(normal, 'testing', 'execute') ? 'testing' : '',
    allows(normal, 'sensitive', 'read') ? 'secrets' : '',
    Object.values(normal).some((actions) => actions.includes('delete')) ? 'deletes' : '',
  ].filter(Boolean)

  return `Custom · ${count} ${count === 1 ? 'grant' : 'grants'}${notable.length ? ` · ${notable.join(', ')}` : ''}`
}

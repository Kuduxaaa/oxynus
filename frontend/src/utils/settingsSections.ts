/**
 * The sections of Settings, chosen with `?section=` so `/settings` keeps
 * opening Privacy and every section has a shareable address.
 */

export type SettingsSection = 'privacy' | 'overview' | 'agents' | 'tokens' | 'permissions' | 'activity' | 'providers' | 'remote'

export interface SectionEntry {
  key:   SettingsSection
  label: string
  sub:   string
  group: 'General' | 'Connections'
}

export const SECTIONS: SectionEntry[] = [
  { key: 'privacy',     label: 'Privacy',         sub: 'Agents, downloads',            group: 'General' },
  { key: 'overview',    label: 'Overview',        sub: 'Status and counts',            group: 'Connections' },
  { key: 'agents',      label: 'External agents', sub: 'Clients that connected',       group: 'Connections' },
  { key: 'tokens',      label: 'MCP tokens',      sub: 'Create, rotate, revoke',       group: 'Connections' },
  { key: 'permissions', label: 'Permissions',     sub: 'Grants per token',             group: 'Connections' },
  { key: 'activity',    label: 'Activity',        sub: 'Audit trail',                  group: 'Connections' },
  { key: 'providers',   label: 'AI providers',    sub: 'Later phase',                  group: 'Connections' },
  { key: 'remote',      label: 'Remote access',   sub: 'Later phase',                  group: 'Connections' },
]

/**
 * The section a query value names; Privacy for anything else.
 */
export function sectionOf(value: unknown): SettingsSection {
  return SECTIONS.find((entry) => entry.key === value)?.key ?? 'privacy'
}

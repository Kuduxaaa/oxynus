/**
 * The sections of Settings and the tabs of its AI & Agents module, read
 * from `?section=` and `?tab=` so `/settings` keeps opening Privacy and
 * every place has a shareable address.
 *
 * The section keys of the earlier Connections pages (`overview`,
 * `agents`, `tokens`, `permissions`, `activity`, `providers`, `remote`)
 * still resolve: each lands on the tab that now holds it, and
 * `?section=tokens&new=1` opens the Add flow at the Bridge step.
 */

import type { IconName } from '@/components/icons/icon-paths'

export type SettingsSection = 'privacy' | 'ai'

export type AiTab = 'overview' | 'connections' | 'access' | 'activity'

export type AddStart = 'choose' | 'standard' | 'bridge'

export interface SectionEntry {
  key:   SettingsSection
  label: string
  sub:   string
  icon:  IconName
  group: 'General' | 'AI'
}

export interface SettingsPlace {
  section: SettingsSection
  tab:     AiTab
  add:     AddStart | null
}

export const SECTIONS: SectionEntry[] = [
  { key: 'privacy', label: 'Privacy',      sub: 'Secrets, exports, Intruder', icon: 'lock',  group: 'General' },
  { key: 'ai',      label: 'AI & Agents',  sub: 'Models, bridges, access',    icon: 'agent', group: 'AI' },
]

export const AI_TABS: { id: AiTab; label: string; icon: IconName }[] = [
  { id: 'overview',    label: 'Overview',    icon: 'graph' },
  { id: 'connections', label: 'Connections', icon: 'plug' },
  { id: 'access',      label: 'Access',      icon: 'key' },
  { id: 'activity',    label: 'Activity',    icon: 'clock' },
]

const LEGACY: Record<string, { tab: AiTab; add?: AddStart }> = {
  overview:    { tab: 'overview' },
  remote:      { tab: 'overview' },
  agents:      { tab: 'connections' },
  providers:   { tab: 'connections', add: 'standard' },
  tokens:      { tab: 'access', add: 'bridge' },
  permissions: { tab: 'access' },
  activity:    { tab: 'activity' },
}

/**
 * Where a query points: the section, the AI tab and whether the Add
 * flow should open (and at which step). Privacy for anything unknown.
 */
export function placeOf(query: Record<string, unknown>): SettingsPlace {
  const section = String(query.section ?? '')
  const wantsNew = query.new === '1'
  const legacy = LEGACY[section]

  if (legacy) {
    return { section: 'ai', tab: legacy.tab, add: wantsNew ? legacy.add ?? 'choose' : null }
  }

  if (section === 'ai') {
    const tab = AI_TABS.find((item) => item.id === query.tab)?.id ?? 'overview'
    const add = ['choose', 'standard', 'bridge'].includes(String(query.new)) ? (query.new as AddStart) : wantsNew ? 'choose' : null

    return { section: 'ai', tab, add }
  }

  return { section: 'privacy', tab: 'overview', add: null }
}

/**
 * The query of a place, without the one-shot Add flag.
 */
export function queryOf(section: SettingsSection, tab: AiTab = 'overview'): Record<string, string> {
  if (section === 'privacy') {
    return {}
  }

  return tab === 'overview' ? { section } : { section, tab }
}

/**
 * Whether a query uses a key of the earlier Connections pages, so the
 * address can be rewritten to the current one.
 */
export function isLegacy(query: Record<string, unknown>): boolean {
  return String(query.section ?? '') in LEGACY
}

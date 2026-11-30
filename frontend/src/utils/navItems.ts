/**
 * Items of the primary navigation rail: the modules of the active vault,
 * those shared across vaults, the planned ones, and Settings, each with its icon, route and "G then key" shortcut.
 * Labels are read in the interface language when shown.
 */

import type { IconName } from '@/components/icons/icon-paths'
import { type MessageKey, t } from '@/i18n'
import type { ViewKey } from '@/types'

export interface NavItem {
  id:       ViewKey
  icon:     IconName
  label:    string
  path:     string
  shortcut: string
}

/**
 * A rail item whose label follows the interface language.
 */
function item(id: ViewKey, icon: IconName, key: MessageKey, path: string, shortcut: string): NavItem {
  return { id, icon, get label() { return t(key) }, path, shortcut }
}

/**
 * Work inside the active vault: everything here reads and writes that
 * vault's research.
 */
export const WORKSPACE: NavItem[] = [
  item('vaults',     'vault',     'shell.nav.vaults',     '/',           'G V'),
  item('proxy',      'proxy',     'shell.nav.proxy',      '/proxy',      'G P'),
  item('targets',    'target',    'shell.nav.targets',    '/targets',    'G T'),
  item('scans',      'scan',      'shell.nav.scans',      '/scans',      'G S'),
  item('findings',   'bug',       'shell.nav.findings',   '/findings',   'G F'),
  item('assets',     'globe',     'shell.nav.assets',     '/assets',     'G D'),
  item('notes',      'note',      'shell.nav.notes',      '/notes',      'G N'),
  item('files',      'folder',    'shell.nav.files',      '/files',      'G E'),
  item('reports',    'report',    'shell.nav.reports',    '/reports',    'G R'),
]

/**
 * Shared across vaults: bug bounty programs, the signature, skill and
 * payload libraries, and the agent.
 */
export const LIBRARY: NavItem[] = [
  item('programs',   'shield',    'shell.nav.programs',   '/programs',   'G B'),
  item('signatures', 'signature', 'shell.nav.signatures', '/signatures', 'G I'),
  item('skills',     'skill',     'shell.nav.skills',     '/skills',     'G K'),
  item('payloads',   'payload',   'shell.nav.payloads',   '/payloads',   'G L'),
  item('agent',      'agent',     'shell.nav.agent',      '/agent',      'G A'),
]

export const PRIMARY: NavItem[] = [...WORKSPACE, ...LIBRARY]

export const PLANNED: NavItem[] = [
  item('workflows', 'workflow', 'shell.nav.workflows', '/workflows', 'G W'),
]

export const SETTINGS: NavItem = item('settings', 'settings', 'shell.nav.settings', '/settings', 'G ,')

export interface NavSection {
  key:   'research' | 'document' | 'library' | 'assist' | 'planned'
  items: NavItem[]
}

const byId = (id: ViewKey): NavItem => [...PRIMARY, ...PLANNED].find((nav) => nav.id === id) as NavItem

/**
 * The channel list of a vault: its overview and the modules that
 * capture and probe (research), then those that record what was found
 * (document).
 */
export const VAULT_SECTIONS: NavSection[] = [
  { key: 'research', items: [byId('vaults'), byId('proxy'), byId('targets'), byId('scans'), byId('assets')] },
  { key: 'document', items: [byId('findings'), byId('notes'), byId('files'), byId('reports')] },
]

/**
 * The channel list of Home: the libraries shared by every vault, the
 * agent, and the modules still planned.
 */
export const HOME_SECTIONS: NavSection[] = [
  { key: 'library', items: [byId('programs'), byId('signatures'), byId('skills'), byId('payloads')] },
  { key: 'assist',  items: [byId('agent')] },
  { key: 'planned', items: PLANNED },
]

/**
 * Whether a route's first segment belongs to Home (shared across
 * vaults) rather than to the active vault.
 */
export function isHomeView(id: string): boolean {
  return id === SETTINGS.id || HOME_SECTIONS.some((section) => section.items.some((nav) => nav.id === id))
}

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

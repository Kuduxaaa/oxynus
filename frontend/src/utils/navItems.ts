/**
 * Items of the primary navigation rail: the modules, the planned ones,
 * and Settings, each with its icon, route and "G then key" shortcut.
 */

import type { IconName } from '@/components/icons/icon-paths'
import type { ViewKey } from '@/types'

export interface NavItem {
  id:       ViewKey
  icon:     IconName
  label:    string
  path:     string
  shortcut: string
}

export const PRIMARY: NavItem[] = [
  { id: 'vaults',     icon: 'vault',     label: 'Vaults',     path: '/',           shortcut: 'G V' },
  { id: 'proxy',      icon: 'proxy',     label: 'Proxy',      path: '/proxy',      shortcut: 'G P' },
  { id: 'targets',    icon: 'target',    label: 'Targets',    path: '/targets',    shortcut: 'G T' },
  { id: 'scans',      icon: 'scan',      label: 'Scans',      path: '/scans',      shortcut: 'G S' },
  { id: 'findings',   icon: 'bug',       label: 'Findings',   path: '/findings',   shortcut: 'G F' },
  { id: 'signatures', icon: 'signature', label: 'Signatures', path: '/signatures', shortcut: 'G I' },
  { id: 'payloads',   icon: 'payload',   label: 'Payloads',   path: '/payloads',   shortcut: 'G L' },
  { id: 'notes',      icon: 'note',      label: 'Notes',      path: '/notes',      shortcut: 'G N' },
  { id: 'reports',    icon: 'report',    label: 'Reports',    path: '/reports',    shortcut: 'G R' },
  { id: 'agent',      icon: 'agent',     label: 'Agent',      path: '/agent',      shortcut: 'G A' },
]

export const PLANNED: NavItem[] = [
  { id: 'workflows', icon: 'workflow', label: 'Workflows', path: '/workflows', shortcut: 'G W' },
]

export const SETTINGS: NavItem = { id: 'settings', icon: 'settings', label: 'Settings', path: '/settings', shortcut: 'G ,' }

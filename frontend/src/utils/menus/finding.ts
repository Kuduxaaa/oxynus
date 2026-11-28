/**
 * The menu of a finding, for its row in the Findings table and on a
 * target's page: open in the inspector, change its status or severity
 * (the current one checked), re-test with a new scan, copy its link or
 * URL, attach it, and delete (asked in the row).
 */

import type { Finding, FindingStatus, Severity } from '@/types'
import { grouped, type MenuItem } from './types'

export const FINDING_STATUSES: FindingStatus[] = [
  'NEW', 'TRIAGING', 'VALIDATED', 'REPORTED', 'ACCEPTED', 'RESOLVED', 'DUPLICATE', 'FALSE_POSITIVE', 'WONT_FIX',
]

export const SEVERITIES: Severity[] = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']

export type FindingAction =
  | 'open' | 'status' | 'severity' | 'retest' | 'link' | 'url' | 'attach' | 'delete'
  | `status:${FindingStatus}` | `severity:${Severity}`

/**
 * "FALSE_POSITIVE" as "False positive".
 */
export function enumLabel(value: string): string {
  const words = value.toLowerCase().replace(/_/g, ' ')

  return words === 'wont fix' ? 'Won’t fix' : words.charAt(0).toUpperCase() + words.slice(1)
}

export function findingMenu(finding: Finding): MenuItem<FindingAction>[] {
  return grouped<FindingAction>(
    [{ id: 'open', label: 'Open', icon: 'finding', shortcut: '↵' }],
    [
      {
        id:       'status',
        label:    'Status',
        icon:     'check',
        children: FINDING_STATUSES.map((status) => ({ id: `status:${status}` as const, label: enumLabel(status), checked: finding.status === status })),
      },
      {
        id:       'severity',
        label:    'Severity',
        icon:     'shield',
        children: SEVERITIES.map((severity) => ({ id: `severity:${severity}` as const, label: enumLabel(severity), checked: finding.severity === severity })),
      },
      { id: 'retest', label: 'Re-test…', icon: 'refresh', handoff: true },
    ],
    [
      { id: 'link', label: 'Copy link', icon: 'note' },
      Boolean(finding.affected_url) && { id: 'url', label: 'Copy URL', icon: 'copy' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [{ id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

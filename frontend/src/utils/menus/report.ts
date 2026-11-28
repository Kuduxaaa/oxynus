/**
 * The menus of a report in the Reports sidebar and of a section in its
 * outline. Status moves that need no validation are offered in the row
 * (submit for review, back to draft, reopen); finalizing validates and
 * confirms, so it stays in the report header.
 */

import type { ReportSection, ReportSummary } from '@/api/reportTypes'
import { EXPORT_FORMATS } from '@/utils/reports/kinds'
import { grouped, type MenuItem } from './types'

export type ReportExportAction = `export:${(typeof EXPORT_FORMATS)[number]['kind']}`

export type ReportAction = 'open' | 'rename' | 'submit' | 'draft' | 'reopen' | 'export' | ReportExportAction | 'attach' | 'delete'

export type SectionAction = 'open' | 'attach' | 'include' | 'exclude' | 'up' | 'down' | 'refresh' | 'delete'

export interface SectionMenuContext {
  locked: boolean
  first:  boolean
  last:   boolean
}

/**
 * The status move a report row offers, if any.
 */
function statusMove(report: ReportSummary): MenuItem<ReportAction> | null {
  if (report.status === 'draft') {
    return { id: 'submit', label: 'Submit for review', icon: 'send' }
  }

  if (report.status === 'in_review') {
    return { id: 'draft', label: 'Back to draft', icon: 'undo' }
  }

  return { id: 'reopen', label: 'Reopen as draft', icon: 'lock' }
}

export function reportMenu(report: ReportSummary): MenuItem<ReportAction>[] {
  return grouped<ReportAction>(
    [
      { id: 'open', label: 'Open', icon: 'report', shortcut: '↵' },
      { id: 'rename', label: 'Rename', icon: 'decoder', shortcut: 'F2', disabled: report.locked, handoff: true },
      statusMove(report),
    ],
    [
      {
        id:       'export',
        label:    'Export technical view',
        icon:     'download',
        children: EXPORT_FORMATS.map((format) => ({ id: `export:${format.kind}` as const, label: format.label })),
      },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [{ id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

export function sectionMenu(section: ReportSection, context: SectionMenuContext): MenuItem<SectionAction>[] {
  const editable = !context.locked

  return grouped<SectionAction>(
    [
      { id: 'open', label: 'Open', icon: 'note', shortcut: '↵' },
      { id: 'attach', label: 'Attach to conversation', icon: 'agent' },
    ],
    [
      editable && (section.included ? { id: 'exclude', label: 'Exclude from the report', icon: 'eye' } : { id: 'include', label: 'Include in the report', icon: 'plus' }),
      editable && section.kind === 'finding' && { id: 'refresh', label: 'Refresh from the finding', icon: 'refresh' },
    ],
    [
      editable && { id: 'up', label: 'Move up', shortcut: 'Alt ↑', disabled: context.first },
      editable && { id: 'down', label: 'Move down', shortcut: 'Alt ↓', disabled: context.last },
    ],
    [editable && { id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

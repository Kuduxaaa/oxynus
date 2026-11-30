/**
 * The menus of a report in the Reports sidebar and of a section in its
 * outline. Status moves that need no validation are offered in the row
 * (submit for review, back to draft, reopen); finalizing validates and
 * confirms, so it stays in the report header.
 */

import { t } from '@/i18n'
import type { ReportSection, ReportSummary } from '@/api/reportTypes'
import { EXPORT_FORMATS } from '@/utils/reports/kinds'
import { grouped, type MenuItem } from './types'

export type ReportExportAction = `export:${(typeof EXPORT_FORMATS)[number]['kind']}`

export type ReportAction = 'open' | 'rename' | 'submit' | 'draft' | 'reopen' | 'export' | ReportExportAction | 'attach' | 'delete'

export type RevisionAction = 'view' | 'restore' | 'copy'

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
    return { id: 'submit', label: t('menus.report.submit'), icon: 'send' }
  }

  if (report.status === 'in_review') {
    return { id: 'draft', label: t('menus.report.draft'), icon: 'undo' }
  }

  return { id: 'reopen', label: t('menus.report.reopen'), icon: 'lock' }
}

export function reportMenu(report: ReportSummary): MenuItem<ReportAction>[] {
  return grouped<ReportAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'report', shortcut: '↵' },
      { id: 'rename', label: t('menus.common.rename'), icon: 'decoder', shortcut: 'F2', disabled: report.locked, handoff: true },
      statusMove(report),
    ],
    [
      {
        id:       'export',
        label:    t('menus.report.export'),
        icon:     'download',
        children: EXPORT_FORMATS.map((format) => ({ id: `export:${format.kind}` as const, label: format.label })),
      },
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [{ id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

export function sectionMenu(section: ReportSection, context: SectionMenuContext): MenuItem<SectionAction>[] {
  const editable = !context.locked

  return grouped<SectionAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'note', shortcut: '↵' },
      { id: 'attach', label: t('menus.common.attach'), icon: 'agent' },
    ],
    [
      editable && (section.included ? { id: 'exclude', label: t('menus.report.exclude'), icon: 'eye' } : { id: 'include', label: t('menus.report.include'), icon: 'plus' }),
      editable && section.kind === 'finding' && { id: 'refresh', label: t('menus.report.refresh'), icon: 'refresh' },
    ],
    [
      editable && { id: 'up', label: t('menus.report.up'), shortcut: 'Alt ↑', disabled: context.first },
      editable && { id: 'down', label: t('menus.report.down'), shortcut: 'Alt ↓', disabled: context.last },
    ],
    [editable && { id: 'delete', label: t('menus.common.delete'), icon: 'trash', danger: true, shortcut: 'Del', handoff: true }],
  )
}

/**
 * The menu of one kept version in a section's history.
 */
export function revisionMenu(locked: boolean): MenuItem<RevisionAction>[] {
  return grouped<RevisionAction>(
    [
      { id: 'view', label: t('menus.revision.view'), icon: 'eye', shortcut: '↵' },
      { id: 'copy', label: t('menus.revision.copy'), icon: 'copy' },
    ],
    [!locked && { id: 'restore', label: t('menus.revision.restore'), icon: 'refresh' }],
  )
}

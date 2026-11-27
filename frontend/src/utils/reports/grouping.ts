/**
 * The reports sidebar: search over title, template and details, grouped
 * by status in review order, most recently changed first in each group.
 */

import type { ReportStatus, ReportSummary } from '@/api/reportTypes'
import { STATUS_LABELS, STATUS_ORDER, TEMPLATE_LABELS } from './kinds'

export interface ReportGroup {
  status: ReportStatus
  label:  string
  items:  ReportSummary[]
}

/**
 * Whether every word of the search appears in the report's title,
 * template or details.
 */
export function matchesReport(report: ReportSummary, search: string): boolean {
  const words = search.toLowerCase().split(/\s+/).filter(Boolean)

  if (!words.length) {
    return true
  }

  const haystack = [
    report.title,
    TEMPLATE_LABELS[report.template],
    report.meta.client,
    report.meta.program,
    report.meta.tester,
    report.branding.org_name,
  ].filter(Boolean).join(' ').toLowerCase()

  return words.every((word) => haystack.includes(word))
}

function changed(report: ReportSummary): number {
  return Date.parse(report.updated_at ?? report.created_at ?? '') || 0
}

/**
 * The matching reports in status groups (empty groups left out).
 */
export function groupReports(reports: ReportSummary[], search = ''): ReportGroup[] {
  const matching = reports.filter((report) => matchesReport(report, search))

  return STATUS_ORDER
    .map((status) => ({
      status,
      label: STATUS_LABELS[status],
      items: matching.filter((report) => report.status === status).sort((a, b) => changed(b) - changed(a)),
    }))
    .filter((group) => group.items.length > 0)
}

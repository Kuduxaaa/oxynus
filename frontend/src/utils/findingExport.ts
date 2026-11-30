/**
 * The download URL of a filtered finding export (`GET /findings/export`)
 * from the Findings page filters: `all` sends nothing, `unassigned`
 * becomes `-`. Pure function.
 */

import { API_BASE } from '@/api/http'

export type FindingExportFormat = 'json' | 'csv' | 'sarif'

export interface FindingExportFilters {
  severity: string
  status:   string
  assignee: string
  search:   string
}

export function findingExportUrl(vaultId: number, filters: FindingExportFilters, format: FindingExportFormat, reveal: boolean): string {
  const params = new URLSearchParams({ format, reveal: String(reveal) })

  if (filters.severity !== 'all') params.append('severity', filters.severity)
  if (filters.status !== 'all') params.append('status', filters.status)
  if (filters.assignee !== 'all') params.append('assignee', filters.assignee === 'unassigned' ? '-' : filters.assignee)
  if (filters.search.trim()) params.append('search', filters.search.trim())

  const path = `${API_BASE}/vaults/${vaultId}/findings/export`

  return `${path}?${params.toString()}`
}

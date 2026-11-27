/**
 * Pure helpers for the scan page: durations, finding counts read from the
 * log, stage progress and the finished-scan engine summary.
 */

import type { ScanLogLine } from '@/api/types'

export type MatchSeverity = 'critical' | 'high' | 'medium' | 'low'

export const MATCH_SEVERITIES: MatchSeverity[] = ['critical', 'high', 'medium', 'low']

const SEVERITY_PREFIX = /^\[(critical|high|medium|low|info)\]/i

export interface StageProgress {
  name:  string
  done:  number
  total: number
}

/**
 * Human duration: "4.2s", "3m 5s", "1h 12m".
 */
export function formatDuration(seconds: number): string {
  if (seconds < 60) {
    return `${seconds.toFixed(1)}s`
  }

  const minutes = Math.floor(seconds / 60)
  const rest = Math.round(seconds % 60)

  return minutes < 60 ? `${minutes}m ${rest}s` : `${Math.floor(minutes / 60)}h ${minutes % 60}m`
}

/**
 * Findings per severity, read from the `[severity]` prefix of finding lines.
 */
export function findingCounts(lines: ScanLogLine[]): Record<MatchSeverity, number> {
  const counts: Record<MatchSeverity, number> = { critical: 0, high: 0, medium: 0, low: 0 }

  for (const line of lines) {
    if (line.level !== 'finding') {
      continue
    }

    const severity = SEVERITY_PREFIX.exec(line.text)?.[1]?.toLowerCase()

    if (severity && severity in counts) {
      counts[severity as MatchSeverity] += 1
    }
  }

  return counts
}

/**
 * Overall completion of the reported stages, 0 to 100.
 */
export function stagePercent(stages: StageProgress[]): number {
  const done = stages.reduce((sum, stage) => sum + stage.done, 0)
  const total = stages.reduce((sum, stage) => sum + stage.total, 0)

  return total > 0 ? Math.min(100, (done / total) * 100) : 0
}

/**
 * What each engine did, from a finished scan's summary.
 */
export function engineSummary(data: Record<string, unknown>): { label: string; value: string }[] {
  const parts: { label: string; value: string }[] = []
  const crawler = data.crawler as Record<string, number> | undefined
  const signature = data.signature as Record<string, number> | undefined

  if (crawler) {
    parts.push({ label: 'Pages crawled',    value: String(crawler.pages_crawled ?? 0) })
    parts.push({ label: 'Injection points', value: String(crawler.endpoints ?? 0) })
    parts.push({ label: 'Parameters',       value: `${crawler.parameters ?? 0} · ${crawler.forms ?? 0} forms` })
  }

  if (signature) {
    parts.push({ label: 'Signatures run', value: String(signature.signatures ?? 0) })
    parts.push({ label: 'Matched',        value: String(signature.matched ?? 0) })

    if (signature.errors) {
      parts.push({ label: 'Errors', value: String(signature.errors) })
    }
  }

  return parts
}

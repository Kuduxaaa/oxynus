/**
 * The active vault's recent research activity: scans and findings,
 * newest first, each able to open its own page.
 */

import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { shortNow, shortUnit } from '@/i18n/format'
import { useFindingsStore } from '@/stores/findings'
import { useScansStore } from '@/stores/scans'
import { useUiStore } from '@/stores/ui'

export type ActivityKind = 'scan' | 'scan-failed' | 'finding'

export interface ActivityEvent {
  key:  string
  at:   Date
  kind: ActivityKind
  text: string
  open: () => void
}

const ACTIVITY_LIMIT = 8

/**
 * Compact age for the activity column ("now", "8m", "3h", "2d", "5w", "1y").
 */
export function shortAge(date: Date, now = Date.now()): string {
  const minutes = Math.round((now - date.getTime()) / 60_000)

  if (minutes < 1) {
    return shortNow()
  }

  if (minutes < 60) {
    return shortUnit(minutes, 'minutes')
  }

  const hours = Math.round(minutes / 60)

  if (hours < 24) {
    return shortUnit(hours, 'hours')
  }

  const days = Math.round(hours / 24)

  if (days < 7) {
    return shortUnit(days, 'days')
  }

  const weeks = Math.round(days / 7)

  return weeks < 52 ? shortUnit(weeks, 'weeks') : shortUnit(Math.round(weeks / 52), 'years')
}

export function useVaultActivity() {
  const scans = useScansStore()
  const findings = useFindingsStore()
  const ui = useUiStore()
  const router = useRouter()

  function openScan(id: number): void {
    scans.open(id).catch(ui.fail)
    void router.push('/scans')
  }

  function openFinding(id: number): void {
    findings.inspect(id)
    void router.push('/findings')
  }

  const events = computed<ActivityEvent[]>(() => {
    const scanEvents = scans.items.map<ActivityEvent>((scan) => {
      const engines = scan.engines.length ? scan.engines.join(', ') : 'scan'
      const found = scan.status === 'COMPLETED' ? ` · ${scan.findings_count} findings` : ''

      return {
        key:  `scan-${scan.id}`,
        at:   scan.completed_at ?? scan.started_at ?? scan.created_at,
        kind: scan.status === 'FAILED' ? 'scan-failed' : 'scan',
        text: `${engines} ${scan.status.toLowerCase()} on ${scan.target_identifier}${found}`,
        open: () => openScan(scan.id),
      }
    })

    const findingEvents = findings.items.map<ActivityEvent>((finding) => ({
      key:  `finding-${finding.id}`,
      at:   finding.created_at,
      kind: 'finding',
      text: `${finding.title} · ${finding.severity.toLowerCase()}${finding.target_identifier ? ` · ${finding.target_identifier}` : ''}`,
      open: () => openFinding(finding.id),
    }))

    return [...scanEvents, ...findingEvents]
      .sort((a, b) => b.at.getTime() - a.at.getTime())
      .slice(0, ACTIVITY_LIMIT)
  })

  return { events }
}

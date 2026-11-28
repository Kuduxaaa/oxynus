/**
 * The objects a reference chip can describe itself from, read from the
 * stores this window already filled (live and filtered history, notes,
 * findings, targets). Nothing is loaded for the chips.
 */

import { computed, type ComputedRef } from 'vue'
import { useFindingsStore } from '@/stores/findings'
import { useHistoryStore } from '@/stores/history'
import { useNotesStore } from '@/stores/notes'
import { useProxyStore } from '@/stores/proxy'
import { useTargetsStore } from '@/stores/targets'
import type { RefSources } from '@/utils/agent/refDescribe'

export function useRefSources(): ComputedRef<RefSources> {
  const proxy = useProxyStore()
  const history = useHistoryStore()
  const notes = useNotesStore()
  const findings = useFindingsStore()
  const targets = useTargetsStore()

  return computed<RefSources>(() => ({
    flows:    history.filtered ? [...history.rows, ...proxy.items] : proxy.items,
    notes:    notes.notes,
    findings: findings.items,
    targets:  targets.items,
  }))
}

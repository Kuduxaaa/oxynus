/**
 * Open a research object referenced from a note: select it in its store
 * where the page shows one object at a time, then go to its page.
 */

import { useRouter } from 'vue-router'
import type { NoteLinkKind } from '@/api/notesTypes'
import { useFindingsStore } from '@/stores/findings'
import { useIntruderStore } from '@/stores/intruder'
import { useNotesStore } from '@/stores/notes'
import { usePayloadsStore } from '@/stores/payloads'
import { useComparerStore } from '@/stores/comparer'
import { useRepeaterStore } from '@/stores/repeater'
import { useScansStore } from '@/stores/scans'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import { objectRoute } from '@/utils/notes/objects'

export function useOpenObject() {
  const router = useRouter()
  const targets = useTargetsStore()
  const findings = useFindingsStore()
  const scans = useScansStore()
  const payloads = usePayloadsStore()
  const intruder = useIntruderStore()
  const repeater = useRepeaterStore()
  const comparer = useComparerStore()
  const notes = useNotesStore()
  const ui = useUiStore()

  return function open(kind: NoteLinkKind, id: number): void {
    const select: Partial<Record<NoteLinkKind, () => unknown>> = {
      target:   () => targets.setActive(id),
      finding:  () => findings.inspect(id),
      scan:     () => scans.open(id),
      payloads: () => payloads.open(id),
      attack:   () => intruder.open(id),
      repeater: () => repeater.select(id),
      comparison: () => comparer.open(id),
      note:     () => notes.open(id),
    }

    Promise.resolve(select[kind]?.()).catch(ui.fail)
    void router.push(objectRoute(kind, id))
  }
}

/**
 * Open a research reference from a conversation in its own module: the
 * kinds a note link opens go through `useOpenObject`, reports through
 * Report Studio, skills through the Skills page; anything Phantom cannot show yet says so.
 */

import { useRouter } from 'vue-router'
import type { BridgeRef } from '@/api/bridgeTypes'
import { useOpenObject } from '@/composables/useOpenObject'
import { t } from '@/i18n'
import { useUiStore } from '@/stores/ui'
import { kindName, noteKind } from '@/utils/agent/refs'

export function useOpenRef() {
  const router = useRouter()
  const openObject = useOpenObject()
  const ui = useUiStore()

  return function open(ref: BridgeRef): void {
    const kind = noteKind(ref)
    const id = Number(ref.id)

    if (kind && Number.isInteger(id)) {
      openObject(kind, id)

      return
    }

    if (ref.kind === 'report' && Number.isInteger(id)) {
      void router.push({ path: '/reports', query: { report: String(id) } })

      return
    }

    if (ref.kind === 'skill') {
      void router.push({ path: '/skills', query: { skill: String(ref.id) } })

      return
    }

    if (ref.kind === 'report_section') {
      void router.push('/reports')

      return
    }

    ui.notify(t('agent.toasts.cannotOpen', { what: t('agent.refs.number', { kind: kindName(ref.kind), id: ref.id }) }))
  }
}

/**
 * Let agents drive this window without a reload
 * (`docs/agents/ui-control.md`). Mounted once, in the app layout: every
 * `ui.action` aimed at this window runs through `runAction` with the
 * router and the stores, and is answered with `{"op": "ui.ack"}` over
 * the same WebSocket. Nothing is sent, saved or deleted on the agent's
 * behalf beyond the autosave flush of unsaved work.
 */

import { onScopeDispose } from 'vue'
import { useRouter } from 'vue-router'
import { realtime } from '@/api/realtime'
import type { UiAction, UiObjectRef } from '@/api/uiControlTypes'
import { useComparerStore } from '@/stores/comparer'
import { useFindingsStore } from '@/stores/findings'
import { useProxyStore } from '@/stores/proxy'
import { useRepeaterStore } from '@/stores/repeater'
import { useUiControlStore } from '@/stores/uiControl'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceContextStore } from '@/stores/workspaceContext'
import { markKey, runAction, type RunnerDeps } from '@/utils/uiControl/runner'
import { flushUnsaved } from '@/utils/uiControl/unsaved'

export function useAgentUiActions(): void {
  const router = useRouter()
  const context = useWorkspaceContextStore()
  const control = useUiControlStore()
  const ui = useUiStore()
  const proxy = useProxyStore()
  const findings = useFindingsStore()
  const comparer = useComparerStore()
  const repeater = useRepeaterStore()

  /**
   * Select the object where its page shows one at a time (routes do the
   * rest: `?flow=`, `?note=`, `?report=`, `?section=`).
   */
  async function focus(ref: UiObjectRef): Promise<void> {
    if (ref.kind === 'flow' && proxy.selectedId !== ref.id) await proxy.select(ref.id)
    if (ref.kind === 'finding') findings.inspect(ref.id)
    if (ref.kind === 'comparison') await comparer.open(ref.id)
    if (ref.kind === 'repeater_tab') await repeater.select(ref.id)
  }

  function highlight(ref: UiObjectRef, action: UiAction): Promise<boolean | null> {
    const spec = action.highlight ?? {}
    const key = ref.kind === 'flow' ? `${markKey(ref)}:${spec.part ?? 'request'}` : markKey(ref)

    return control.highlight(key, spec)
  }

  const deps: Omit<RunnerDeps, 'windowId'> = {
    allows:    (id) => control.allows(id),
    flush:     flushUnsaved,
    go:        async (route) => void (await router.push(route)),
    focus,
    highlight,
    select:    (module, ids) => control.select(module, ids),
    notify:    (text) => ui.notify(text),
  }

  const off = realtime.on('ui.action', (message) => {
    void runAction(message.data as UiAction, { ...deps, windowId: context.windowId }).then((ack) => ack && realtime.publish({ ...ack }))
  })

  onScopeDispose(off)
}

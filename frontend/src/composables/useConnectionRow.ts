/**
 * What a connection row needs to act, shared by the Connections list
 * and the Access list: its menu items, running one of them, the in-row
 * confirmation before delete or revoke, and the busy state.
 */

import { type Ref, computed, ref } from 'vue'
import { t } from '@/i18n'
import { type RowAction, rowDead, rowMenu } from '@/utils/connections/rowMenu'
import type { ConnectionRow } from '@/utils/connections/unified'
import { useAiComposer } from './useAiComposer'
import { useConnectionActions } from './useConnectionActions'

export function useConnectionRow(row: Ref<ConnectionRow>) {
  const composer = useAiComposer()
  const actions = useConnectionActions()

  const confirming = ref<boolean>(false)

  const items = computed(() => rowMenu(row.value))
  const dead = computed<boolean>(() => rowDead(row.value))
  const busy = computed<boolean>(() => actions.busy.value === row.value.key)
  const question = computed<string>(() => row.value.provider ? t('ai.row.deleteAsk') : t('ai.row.revokeAsk'))
  const verb = computed<string>(() => row.value.provider ? t('common.actions.delete') : t('common.actions.revoke'))

  /**
   * Open the composer on this connection.
   */
  function edit(): void {
    if (row.value.provider) {
      composer.editProvider(row.value.provider)
    } else if (row.value.token) {
      composer.editToken(row.value.token)
    }
  }

  /**
   * Run one menu action.
   */
  function run(action: RowAction): void {
    const current = row.value

    if (action === 'edit') {
      edit()
    } else if (action === 'test') {
      void actions.test(current)
    } else if (action === 'enable' || action === 'disable') {
      void actions.enable(current, action === 'enable')
    } else if (action === 'rotate') {
      void actions.rotate(current)
    } else if (action === 'disconnect') {
      void actions.disconnect(current)
    } else {
      confirming.value = true
    }
  }

  /**
   * Delete the provider or revoke the token, once confirmed.
   */
  function finish(): void {
    const current = row.value

    confirming.value = false
    void (current.provider ? actions.remove(current) : actions.revoke(current))
  }

  return { items, dead, busy, confirming, question, verb, edit, run, finish }
}

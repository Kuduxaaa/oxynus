/**
 * The actions of a connection row in Settings → AI & Agents: test,
 * enable or disable and delete a model provider; rotate, revoke or
 * disconnect a Bridge connection. Failures are reported; a rotated
 * token opens the composer once with its new secret and commands.
 */

import { ref } from 'vue'
import { t, tn } from '@/i18n'
import { useConnectionsStore } from '@/stores/connections'
import { useProvidersStore } from '@/stores/providers'
import { useUiStore } from '@/stores/ui'
import type { ConnectionRow } from '@/utils/connections/unified'
import { type BridgeClient, useAiComposer } from './useAiComposer'

/**
 * The Bridge client a connection was made for, from what connected.
 */
export function clientOf(row: ConnectionRow): BridgeClient {
  const names = row.agents.map((agent) => `${agent.implementation ?? ''} ${agent.display_name}`.toLowerCase())

  return names.some((name) => name.includes('claude')) || row.name.toLowerCase().includes('claude') ? 'claude_code' : 'mcp'
}

export function useConnectionActions() {
  const providers = useProvidersStore()
  const connections = useConnectionsStore()
  const composer = useAiComposer()
  const ui = useUiStore()

  const busy = ref<string | null>(null)

  /**
   * Run one action on a row, marking it busy and reporting failures.
   */
  async function act(row: ConnectionRow, run: () => Promise<unknown>): Promise<void> {
    busy.value = row.key

    try {
      await run()
    } catch (error) {
      ui.fail(error)
    } finally {
      busy.value = null
    }
  }

  const test = (row: ConnectionRow) => act(row, async () => {
    const result = await providers.test(row.provider!.id)

    ui.notify(result.ok ? tn('ai.actions.testOk', result.model_count, { name: row.name, ms: result.latency_ms }) : t('ai.actions.testFailed', { name: row.name, reason: result.message ?? result.code ?? '' }), result.ok ? 'neutral' : 'danger')
  })

  const enable = (row: ConnectionRow, value: boolean) => act(row, () => providers.update(row.provider!.id, { enabled: value }))

  const remove = (row: ConnectionRow) => act(row, async () => {
    await providers.remove(row.provider!.id)
    ui.notify(t('ai.actions.removed', { name: row.name }), 'neutral')
  })

  const rotate = (row: ConnectionRow) => act(row, async () => {
    composer.issued(await connections.rotate(row.token!.id), clientOf(row), true)
  })

  const revoke = (row: ConnectionRow) => act(row, () => connections.revoke(row.token!.id))

  const disconnect = (row: ConnectionRow) => act(row, async () => {
    for (const agent of row.agents) {
      await connections.disconnect(agent.id)
    }
  })

  return { busy, test, enable, remove, rotate, revoke, disconnect }
}

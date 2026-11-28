/**
 * The MCP server switch and this machine's launch facts (Settings →
 * Connections). Only the user changes it, from this interface; the
 * backend refuses agents. Changes from another window arrive as
 * `settings.updated` with key `mcp.enabled`.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { realtime } from '@/api/realtime'
import { settingsApi } from '@/api/resources'
import type { McpSwitch } from '@/api/settingsTypes'
import { t } from '@/i18n'
import { useUiStore } from '@/stores/ui'

export const useMcpSwitchStore = defineStore('mcpSwitch', () => {
  const ui = useUiStore()

  const state = ref<McpSwitch | null>(null)
  const loadError = ref<string | null>(null)
  const saving = ref<boolean>(false)

  /**
   * Read the switch and the launch facts.
   */
  async function load(): Promise<void> {
    try {
      state.value = await settingsApi.mcp()
      loadError.value = null
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : String(error)
    }
  }

  /**
   * Turn MCP on or off.
   */
  async function save(enabled: boolean): Promise<void> {
    saving.value = true

    try {
      state.value = await settingsApi.saveMcp(enabled)
      ui.notify(enabled ? t('connections.mcp.turnedOn') : t('connections.mcp.turnedOff'))
    } catch (error) {
      ui.fail(error)
    } finally {
      saving.value = false
    }
  }

  realtime.on('settings.updated', (message) => {
    const data = message.data as { key?: string; value?: unknown }

    if (data.key === 'mcp.enabled' && typeof data.value === 'boolean' && state.value) {
      state.value = { ...state.value, enabled: data.value }
    }
  })

  return { state, loadError, saving, load, save }
})

/**
 * The MCP and export redaction policies.
 *
 * Only the user changes them, from this interface; the backend refuses
 * changes made through MCP. Changes from another window arrive as
 * `settings.updated` events.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { realtime } from '@/api/realtime'
import { settingsApi } from '@/api/resources'
import type { RedactionSettings, RedactionSettingsInput } from '@/api/types'
import { useUiStore } from '@/stores/ui'

export const useRedactionStore = defineStore('redaction', () => {
  const ui = useUiStore()

  const policy = ref<RedactionSettings | null>(null)
  const loadError = ref<string | null>(null)
  const saving = ref<boolean>(false)

  async function load(): Promise<void> {
    try {
      policy.value = await settingsApi.redaction()
      loadError.value = null
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : String(error)
    }
  }

  async function ensure(): Promise<RedactionSettings | null> {
    if (!policy.value) {
      await load()
    }

    return policy.value
  }

  async function save(input: RedactionSettingsInput, message: string): Promise<void> {
    saving.value = true

    try {
      policy.value = await settingsApi.saveRedaction(input)
      ui.notify(message)
    } catch (error) {
      ui.fail(error)
    } finally {
      saving.value = false
    }
  }

  realtime.on('settings.updated', (message) => {
    const data = message.data as { key?: string; value?: RedactionSettings }

    if (data.key === 'redaction' && data.value) {
      policy.value = data.value
    }
  })

  return { policy, loadError, saving, load, ensure, save }
})

/**
 * Form state for the proxy listener settings: loads the saved address on
 * mount, tracks the edited interface and port, validates the port, and
 * saves (which restarts a running listener) or discards the changes.
 */

import { computed, onMounted, ref, watch, type ComputedRef, type Ref } from 'vue'
import { proxyApi } from '@/api/resources'
import type { ProxySettings } from '@/api/types'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'

export interface ProxySettingsForm {
  settings:      Ref<ProxySettings | null>
  loadError:     Ref<string | null>
  host:          Ref<string>
  port:          Ref<number>
  saving:        Ref<boolean>
  portError:     ComputedRef<string | null>
  dirty:         ComputedRef<boolean>
  exposedChoice: ComputedRef<boolean>
  load:          () => Promise<void>
  save:          () => Promise<void>
  discard:       () => void
}

const LOOPBACK = new Set(['127.0.0.1', '::1', 'localhost'])

/**
 * Whether an address only accepts connections from this machine.
 */
export function isLoopback(address: string): boolean {
  return LOOPBACK.has(address)
}

/**
 * Proxy listener settings form, loaded when the calling component mounts.
 */
export function useProxySettingsForm(): ProxySettingsForm {
  const proxy = useProxyStore()
  const ui = useUiStore()

  const settings = ref<ProxySettings | null>(null)
  const loadError = ref<string | null>(null)
  const host = ref<string>('')
  const port = ref<number>(8080)
  const saving = ref<boolean>(false)

  const portError = computed<string | null>(() =>
    Number.isInteger(port.value) && port.value >= 1 && port.value <= 65535 ? null : 'Port must be between 1 and 65535',
  )

  const dirty = computed<boolean>(() =>
    Boolean(settings.value && (host.value !== settings.value.host || port.value !== settings.value.port)),
  )

  const exposedChoice = computed<boolean>(() => Boolean(host.value) && !isLoopback(host.value))

  watch(settings, (value) => {
    if (value) {
      host.value = value.host
      port.value = value.port
    }
  })

  onMounted(load)

  async function load(): Promise<void> {
    loadError.value = null

    try {
      settings.value = await proxyApi.settings()
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : 'Could not load proxy settings'
    }
  }

  async function save(): Promise<void> {
    if (portError.value || !dirty.value) {
      return
    }

    saving.value = true

    try {
      settings.value = await proxyApi.saveSettings({ host: host.value, port: port.value })
      await proxy.loadStatus()
      ui.notify(proxy.status?.running ? 'Proxy restarted on the new address' : 'Proxy address saved')
    } catch (error) {
      ui.fail(error)
    } finally {
      saving.value = false
    }
  }

  function discard(): void {
    if (settings.value) {
      host.value = settings.value.host
      port.value = settings.value.port
    }
  }

  return { settings, loadError, host, port, saving, portError, dirty, exposedChoice, load, save, discard }
}

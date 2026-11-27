/**
 * Upstream TLS verification settings, shared by the settings card and the
 * "skip verification for this host" action on failed requests.
 *
 * The backend owns the settings; every change is a full PUT built from the
 * last saved state, and the response replaces the local copy.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { proxyApi } from '@/api/resources'
import type { UpstreamTls, UpstreamTlsInput } from '@/api/types'
import { useUiStore } from '@/stores/ui'
import { coveredBy, tlsInput } from '@/utils/upstreamTls'

export const useUpstreamTlsStore = defineStore('upstreamTls', () => {
  const ui = useUiStore()

  const settings = ref<UpstreamTls | null>(null)
  const loadError = ref<string | null>(null)
  const saving = ref<boolean>(false)

  async function load(): Promise<void> {
    try {
      settings.value = await proxyApi.tls()
      loadError.value = null
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : String(error)
    }
  }

  async function ensure(): Promise<UpstreamTls | null> {
    if (!settings.value) {
      await load()
    }

    return settings.value
  }

  /**
   * Save a change; returns false (with a toast) when the backend refuses.
   */
  async function save(change: Partial<UpstreamTlsInput>): Promise<boolean> {
    const current = await ensure()

    if (!current) {
      return false
    }

    saving.value = true

    try {
      settings.value = await proxyApi.saveTls(tlsInput(current, change))

      return true
    } catch (error) {
      ui.fail(error)

      return false
    } finally {
      saving.value = false
    }
  }

  async function addException(pattern: string): Promise<boolean> {
    const current = await ensure()

    if (!current) {
      return false
    }

    const existing = coveredBy(current.insecure_hosts, pattern)

    if (existing) {
      ui.notify(`${pattern} is already covered by ${existing}`)

      return true
    }

    const saved = await save({ insecure_hosts: [...current.insecure_hosts, pattern] })

    if (saved) {
      ui.notify(`Certificates for ${pattern} are no longer verified`)
    }

    return saved
  }

  async function removeException(pattern: string): Promise<void> {
    const current = await ensure()

    if (current && (await save({ insecure_hosts: current.insecure_hosts.filter((item) => item !== pattern) }))) {
      ui.notify(`${pattern} is verified again`)
    }
  }

  return { settings, loadError, saving, load, save, addException, removeException }
})

/**
 * What a vault holds beyond its own statistics: captured traffic (hosts
 * and request counts) and payload collections. Loaded from the backend
 * for the active vault and refreshed when it changes, when new traffic
 * arrives, or when a scope change re-flags the history.
 */

import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'
import { realtime } from '@/api/realtime'
import { payloadsApi, proxyApi } from '@/api/resources'
import type { HostSummary } from '@/api/types'

const REFRESH_MS = 4000

export function useVaultPulse(vaultId: Ref<number | null>) {
  const hosts = ref<HostSummary[]>([])
  const collections = ref<number>(0)
  const loading = ref<boolean>(false)

  const requests = computed<number>(() => hosts.value.reduce((sum, host) => sum + host.count, 0))
  const inScopeHosts = computed<number>(() => hosts.value.filter((host) => host.in_scope).length)
  const topHosts = computed<HostSummary[]>(() => [...hosts.value].sort((a, b) => b.count - a.count).slice(0, 6))

  let stale = false
  let timer: number | null = null

  async function load(): Promise<void> {
    const id = vaultId.value

    if (id === null) {
      hosts.value = []
      collections.value = 0

      return
    }

    loading.value = true

    try {
      const [hostList, collectionList] = await Promise.all([
        proxyApi.hosts(id),
        payloadsApi.collections(id, { visibility: 'vault' }),
      ])

      if (vaultId.value === id) {
        hosts.value = hostList
        collections.value = collectionList.length
      }
    } catch {
      hosts.value = []
    } finally {
      loading.value = false
    }
  }

  const stop = realtime.on('proxy.flow', () => {
    if (stale) {
      return
    }

    stale = true
    timer = window.setTimeout(() => {
      stale = false
      void load()
    }, REFRESH_MS)
  })

  const stopRescope = realtime.on('proxy.rescoped', () => void load())

  watch(vaultId, () => void load(), { immediate: true })

  onBeforeUnmount(() => {
    stop()
    stopRescope()

    if (timer !== null) {
      window.clearTimeout(timer)
    }
  })

  return { hosts, topHosts, requests, inScopeHosts, collections, loading, reload: load }
}

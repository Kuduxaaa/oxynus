/**
 * The last diagnostics report of the running workstation, read at start,
 * every five minutes and whenever Settings → Diagnostics checks again.
 * The rail shows a mark on Settings only while something is wrong.
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { systemApi } from '@/api/resources'
import type { Diagnostics } from '@/api/types'

const POLL_MS = 5 * 60 * 1000

export const useDiagnosticsStore = defineStore('diagnostics', () => {
  const report = ref<Diagnostics | null>(null)
  const loading = ref<boolean>(false)
  const error = ref<string | null>(null)

  let timer: ReturnType<typeof setInterval> | undefined

  const attention = computed<'warn' | 'fail' | null>(() => {
    const state = report.value?.state

    return state === 'warn' || state === 'fail' ? state : null
  })

  async function load(): Promise<void> {
    loading.value = true
    error.value = null

    try {
      report.value = await systemApi.diagnostics()
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : String(failure)
    } finally {
      loading.value = false
    }
  }

  /**
   * Read now and keep reading every five minutes.
   */
  function watchHealth(): void {
    void load()
    clearInterval(timer)
    timer = setInterval(() => void load(), POLL_MS)
  }

  return { report, loading, error, attention, load, watchHealth }
})

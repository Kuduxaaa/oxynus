/**
 * The emergency stop as the backend reports it, followed live
 * (`safety.halt`) and read again after a reconnect. Stopping and
 * lifting go to the backend; this store never decides on its own.
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { realtime } from '@/api/realtime'
import { systemApi } from '@/api/resources'
import type { SafetyState } from '@/api/types'

export const useSafetyStore = defineStore('safety', () => {
  const state = ref<SafetyState | null>(null)
  const busy = ref<boolean>(false)

  const halted = computed<boolean>(() => state.value?.halted === true)

  async function load(): Promise<void> {
    state.value = await systemApi.haltState().catch(() => state.value)
  }

  async function stop(reason?: string): Promise<void> {
    busy.value = true

    try {
      state.value = await systemApi.halt(reason)
    } finally {
      busy.value = false
    }
  }

  async function resume(): Promise<void> {
    busy.value = true

    try {
      state.value = await systemApi.resume()
    } finally {
      busy.value = false
    }
  }

  realtime.on('safety.halt', (message) => {
    state.value = (message.data as SafetyState | undefined) ?? state.value
  })

  realtime.on('reconnected', () => void load())

  return { state, busy, halted, load, stop, resume }
})

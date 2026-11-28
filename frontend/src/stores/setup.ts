/**
 * First-run setup state from the backend (`GET /system/setup`), read
 * once per page load by the router guard and updated when the user
 * finishes the onboarding. A backend that does not answer within a few
 * seconds leaves the state unknown, so the shell can show its offline
 * state instead of waiting; the next navigation asks again.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { systemApi } from '@/api/resources'
import type { SetupState } from '@/api/types'

const WAIT_MS = 4000

export const useSetupStore = defineStore('setup', () => {
  const state = ref<SetupState | null>(null)

  let pending: Promise<SetupState | null> | null = null

  /**
   * The setup state, asked of the backend when not known yet.
   */
  async function ensure(): Promise<SetupState | null> {
    if (state.value) {
      return state.value
    }

    pending ??= systemApi
      .setup(AbortSignal.timeout(WAIT_MS))
      .then((value) => (state.value = value))
      .catch(() => null)
      .finally(() => (pending = null))

    return pending
  }

  /**
   * Mark setup as finished.
   */
  async function complete(): Promise<SetupState> {
    state.value = await systemApi.completeSetup()

    return state.value
  }

  return { state, ensure, complete }
})

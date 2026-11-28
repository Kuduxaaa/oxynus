/**
 * The "what will be shared" confirmation of provider conversations: the
 * session asks with the backend's preview (destination, redacted context
 * view, references with sensitive ones flagged, functions offered) and
 * waits for the user's answer from the confirmation panel.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { SharingPreview } from '@/api/providerTypes'

export interface ShareRequest {
  preview: SharingPreview
  reason:  'first' | 'sensitive'
}

export const useAgentShareStore = defineStore('agentShare', () => {
  const request = ref<ShareRequest | null>(null)

  let answer: ((value: boolean) => void) | null = null

  /**
   * Show a preview and wait for Confirm or Cancel.
   */
  function ask(next: ShareRequest): Promise<boolean> {
    answer?.(false)
    request.value = next

    return new Promise<boolean>((resolve) => {
      answer = resolve
    })
  }

  /**
   * The user's answer.
   */
  function decide(value: boolean): void {
    answer?.(value)
    answer = null
    request.value = null
  }

  return { request, ask, decide }
})

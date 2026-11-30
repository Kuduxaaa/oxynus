/**
 * The export review waiting for a decision (`PExportReview`, mounted
 * once in the layout): any export (findings, HAR from the history menu
 * or a row menu) asks here first, and its own export runs only when the
 * user confirms.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { ExportReview } from '@/api/types'

export interface ReviewRequest {
  description: string
  reveal:      boolean
  noun:        [string, string]
  load:        () => Promise<ExportReview>
  confirm:     () => void
}

export const useExportReviewStore = defineStore('exportReview', () => {
  const pending = ref<ReviewRequest | null>(null)

  function request(review: ReviewRequest): void {
    pending.value = review
  }

  function close(): void {
    pending.value = null
  }

  return { pending, request, close }
})

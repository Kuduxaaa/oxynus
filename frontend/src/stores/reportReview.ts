/**
 * Review state of the open report: reviewer comments, the latest
 * validation and the snapshots.
 *
 * Validation is re-run shortly after the report changes (any
 * `report.updated` of the open report, ours or someone else's), so the
 * outline's warning dots follow the writing without a manual check.
 */

import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import { realtime } from '@/api/realtime'
import { reportsApi } from '@/api/resources'
import type { ReportComment, ReportSummary, ReportValidation, Snapshot, SnapshotSummary } from '@/api/reportTypes'
import { useReportsStore } from '@/stores/reports'
import { useVaultsStore } from '@/stores/vaults'

const REVALIDATE_MS = 900

export const useReportReviewStore = defineStore('reportReview', () => {
  const vaults = useVaultsStore()
  const reports = useReportsStore()

  const comments = ref<ReportComment[]>([])
  const validation = ref<ReportValidation | null>(null)
  const validating = ref<boolean>(false)
  const validatedAt = ref<number>(0)
  const snapshots = ref<SnapshotSummary[]>([])
  const snapshotsLoaded = ref<boolean>(false)

  let timer: number | undefined

  function ids(): { vault: number; report: number } | null {
    const report = reports.active

    return report && vaults.activeId !== null ? { vault: vaults.activeId, report: report.id } : null
  }

  async function validate(): Promise<ReportValidation | null> {
    const target = ids()

    window.clearTimeout(timer)

    if (!target) {
      return null
    }

    validating.value = true

    try {
      const result = await reportsApi.validate(target.vault, target.report)

      if (reports.active?.id === target.report) {
        validation.value = result
        validatedAt.value = Date.now()
      }

      return result
    } catch {
      return null
    } finally {
      validating.value = false
    }
  }

  function revalidateSoon(): void {
    window.clearTimeout(timer)
    timer = window.setTimeout(() => void validate(), REVALIDATE_MS)
  }

  async function loadComments(): Promise<void> {
    const target = ids()

    comments.value = target ? await reportsApi.comments(target.vault, target.report).catch(() => comments.value) : []
  }

  async function addComment(body: string, sectionId: number | null): Promise<void> {
    const target = ids()

    if (target) {
      comments.value = [...comments.value, await reportsApi.addComment(target.vault, target.report, body, sectionId)]
    }
  }

  async function changeComment(id: number, input: { body?: string; resolved?: boolean }): Promise<void> {
    const target = ids()

    if (target) {
      const comment = await reportsApi.updateComment(target.vault, target.report, id, input)

      comments.value = comments.value.map((item) => (item.id === id ? comment : item))
    }
  }

  async function removeComment(id: number): Promise<void> {
    const target = ids()

    if (target) {
      await reportsApi.removeComment(target.vault, target.report, id)
      comments.value = comments.value.filter((item) => item.id !== id)
    }
  }

  async function loadSnapshots(): Promise<void> {
    const target = ids()

    snapshots.value = target ? await reportsApi.snapshots(target.vault, target.report).catch(() => snapshots.value) : []
    snapshotsLoaded.value = true
  }

  async function createSnapshot(label: string | null): Promise<Snapshot | null> {
    const target = ids()

    if (!target) {
      return null
    }

    const snapshot = await reportsApi.createSnapshot(target.vault, target.report, label)

    await loadSnapshots()

    return snapshot
  }

  realtime.on('report.updated', (message) => {
    const data = message.data as { action: string; report: ReportSummary }

    if (data.report.id !== reports.active?.id) {
      return
    }

    revalidateSoon()

    if (data.action.startsWith('comment_')) {
      void loadComments()
    }

    if (data.action === 'snapshot_created' || data.action === 'status_changed') {
      void loadSnapshots()
    }
  })

  watch(() => reports.active?.id, (id) => {
    comments.value = []
    validation.value = null
    snapshots.value = []
    snapshotsLoaded.value = false

    if (id !== undefined) {
      void loadComments()
      void validate()
    }
  }, { immediate: true })

  return {
    comments, validation, validating, validatedAt, snapshots, snapshotsLoaded,
    validate, revalidateSoon, loadComments, addComment, changeComment, removeComment, loadSnapshots, createSnapshot,
  }
})

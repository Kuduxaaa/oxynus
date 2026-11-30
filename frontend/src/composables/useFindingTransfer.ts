/**
 * Export and import findings (`docs/guides/findings.md`, "Import and
 * export").
 *
 * Export: the filtered findings as JSON, CSV or SARIF under the export
 * redaction policy; the URL is probed first so the backend's refusal
 * (a choice needed, not allowed unmasked) shows as a message, then the
 * file downloads through a link. Import: a JSON, CSV or SARIF text is
 * previewed (dry run) before anything is saved.
 */

import { computed, ref } from 'vue'
import { probe } from '@/api/http'
import { findingsApi } from '@/api/resources'
import type { FindingImportFormat, FindingImportResult } from '@/api/types'
import { useRedactionStore } from '@/stores/redaction'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { findingExportUrl, type FindingExportFilters, type FindingExportFormat } from '@/utils/findingExport'

export function useFindingTransfer(filters: () => FindingExportFilters) {
  const redaction = useRedactionStore()
  const vaults = useVaultsStore()
  const ui = useUiStore()

  const busy = ref<boolean>(false)
  const canReveal = computed<boolean>(() => (redaction.policy?.export.mode ?? 'redact') !== 'redact')

  async function exportAs(format: FindingExportFormat, reveal: boolean): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null || busy.value) return

    const url = findingExportUrl(vaultId, filters(), format, reveal)

    busy.value = true

    try {
      const headers = await probe(url)
      const entries = Number(headers.get('x-phantom-entries') ?? 0)
      const link = document.createElement('a')

      link.href = url
      link.download = ''
      link.rel = 'noopener'
      link.click()

      ui.notify(`Exporting ${entries.toLocaleString()} ${entries === 1 ? 'finding' : 'findings'} as ${format.toUpperCase()}${headers.get('x-phantom-redacted') === 'true' ? ', secrets masked' : ''}`)
    } catch (error) {
      ui.fail(error)
    } finally {
      busy.value = false
    }
  }

  async function importText(format: FindingImportFormat, content: string, dryRun: boolean, targetId: number | null): Promise<FindingImportResult | null> {
    const vaultId = vaults.activeId

    if (vaultId === null) return null

    try {
      return await findingsApi.importFindings(vaultId, { format, content, dry_run: dryRun, target_id: targetId ?? undefined })
    } catch (error) {
      ui.fail(error)

      return null
    }
  }

  return { busy, canReveal, exportAs, importText, loadPolicy: () => redaction.ensure() }
}

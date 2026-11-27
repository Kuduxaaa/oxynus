/**
 * Export the history as HAR under the export redaction policy.
 *
 * The backend refuses an export that is too large (422), needs a choice
 * (409) or is not allowed unmasked (403) before it streams anything, so
 * the export is first probed (status and headers only, body cancelled)
 * and the backend's message shown as a toast; only then the streamed
 * file is downloaded through a link.
 */

import { computed, ref } from 'vue'
import { probe } from '@/api/http'
import { useRedactionStore } from '@/stores/redaction'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { harExportUrl, type HarExportScope } from '@/utils/har'

export function useHarExport(scope: () => HarExportScope) {
  const redaction = useRedactionStore()
  const vaults = useVaultsStore()
  const ui = useUiStore()

  const exporting = ref<boolean>(false)

  const canReveal = computed<boolean>(() => (redaction.policy?.export.mode ?? 'redact') !== 'redact')

  async function run(reveal: boolean): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null || exporting.value) {
      return
    }

    const url = harExportUrl(vaultId, scope(), reveal)

    exporting.value = true

    try {
      const headers = await probe(url)
      const entries = Number(headers.get('x-phantom-entries') ?? 0)
      const masked = headers.get('x-phantom-redacted') === 'true'

      const link = document.createElement('a')

      link.href = url
      link.download = ''
      link.rel = 'noopener'
      link.click()

      ui.notify(`Exporting ${entries.toLocaleString()} ${entries === 1 ? 'request' : 'requests'} as HAR${masked ? ', secrets masked' : ''}`)
    } catch (error) {
      ui.fail(error)
    } finally {
      exporting.value = false
    }
  }

  return { exporting, canReveal, run, loadPolicy: () => redaction.ensure() }
}

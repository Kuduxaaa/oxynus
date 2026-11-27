/**
 * State of a HAR import: the chosen file, its dry-run preview (nothing is
 * stored), the in-scope-only option, and the import itself. The history
 * reloads on the backend's `proxy.imported` event.
 */

import { computed, ref } from 'vue'
import type { HarImportResult } from '@/api/harTypes'
import { proxyApi } from '@/api/resources'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { importCount } from '@/utils/har'

const PREVIEW_ROWS = 12

export function useHarImport() {
  const vaults = useVaultsStore()
  const ui = useUiStore()

  const file = ref<File | null>(null)
  const preview = ref<HarImportResult | null>(null)
  const error = ref<string | null>(null)
  const checking = ref<boolean>(false)
  const importing = ref<boolean>(false)
  const inScopeOnly = ref<boolean>(false)

  const count = computed<number>(() => (preview.value ? importCount(preview.value, inScopeOnly.value) : 0))

  async function choose(selected: File | null): Promise<void> {
    file.value = selected
    preview.value = null
    error.value = null

    const vaultId = vaults.activeId

    if (!selected || vaultId === null) {
      return
    }

    checking.value = true

    try {
      preview.value = await proxyApi.importHar(vaultId, selected, { dry_run: true, preview: PREVIEW_ROWS })
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : String(failure)
    } finally {
      checking.value = false
    }
  }

  /**
   * Store the flows; resolves to whether it succeeded.
   */
  async function run(): Promise<boolean> {
    const vaultId = vaults.activeId

    if (!file.value || vaultId === null || importing.value) {
      return false
    }

    importing.value = true

    try {
      const result = await proxyApi.importHar(vaultId, file.value, { in_scope_only: inScopeOnly.value, preview: 0 })

      ui.notify(`Imported ${result.imported.toLocaleString()} ${result.imported === 1 ? 'request' : 'requests'} into ${vaults.active?.name ?? 'the vault'}`)

      return true
    } catch (failure) {
      ui.fail(failure)

      return false
    } finally {
      importing.value = false
    }
  }

  function reset(): void {
    file.value = null
    preview.value = null
    error.value = null
    inScopeOnly.value = false
  }

  return { file, preview, error, checking, importing, inScopeOnly, count, choose, run, reset }
}

export type HarImportState = ReturnType<typeof useHarImport>

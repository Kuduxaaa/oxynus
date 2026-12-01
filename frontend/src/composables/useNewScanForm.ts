/**
 * State and submission of the new-scan form: target and start URL,
 * engines, signature severities and tags, crawl and HTTP settings, and
 * where it runs (this workstation or an approved execution environment).
 * Resets to defaults whenever the form opens; backend refusals (an
 * out-of-scope start URL, for instance) are kept as an inline error.
 */

import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import type { EngineInfo, Severity } from '@/api/types'
import { environmentsApi } from '@/api/resources'
import type { ExecutionEnvironment } from '@/api/types'
import { useScansStore } from '@/stores/scans'
import { useVaultsStore } from '@/stores/vaults'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import type { Target } from '@/types'
import { defaultUrl, parseHeaders, toInt } from '@/utils/scanForm'

interface NewScanProps {
  open:      boolean
  targetId?: number
}

export function useNewScanForm(props: NewScanProps, close: () => void) {
  const scans = useScansStore()
  const targets = useTargetsStore()
  const ui = useUiStore()
  const vaults = useVaultsStore()
  const router = useRouter()

  const DEFAULT_ENGINES = ['crawler', 'signature']
  const SEVERITIES: Severity[] = ['critical', 'high', 'medium', 'low', 'info']

  const targetId = ref<string>('')
  const url = ref<string>('')
  const selectedEngines = ref<string[]>([])
  const severities = ref<Severity[]>([])
  const tags = ref<string>('')
  const depth = ref<string>('3')
  const maxPages = ref<string>('100')
  const concurrency = ref<string>('10')
  const followRedirects = ref<boolean>(false)
  const recordHistory = ref<boolean>(false)
  const headers = ref<string>('')
  const error = ref<string>('')
  const submitting = ref<boolean>(false)
  const environment = ref<string>('')
  const environments = ref<ExecutionEnvironment[]>([])

  /**
   * Where a scan can run: this workstation, or an enabled execution
   * environment approved for the active vault.
   */
  const environmentOptions = computed(() => [
    { value: '', label: 'This workstation' },
    ...environments.value
      .filter((item) => item.enabled && vaults.activeId !== null && item.vault_ids.includes(vaults.activeId))
      .map((item) => ({ value: String(item.id), label: item.name })),
  ])

  async function loadEnvironments(): Promise<void> {
    try {
      environments.value = await environmentsApi.list()
    } catch {
      environments.value = []
    }
  }

  const available = computed<EngineInfo[]>(() => scans.engines)

  const scannable = computed<Target[]>(() => targets.items.filter((t) => !t.is_wildcard))

  const targetOptions = computed(() =>
    scannable.value.map((t) => ({ value: String(t.id), label: t.identifier })),
  )

  const target = computed<Target | undefined>(() => scannable.value.find((t) => String(t.id) === targetId.value))

  const canSubmit = computed<boolean>(
    () => !!target.value && url.value.trim() !== '' && selectedEngines.value.length > 0 && !submitting.value,
  )

  /**
   * Restore defaults and preselect the requested (or active) target.
   */
  function reset(): void {
    const preferred =
      scannable.value.find((t) => t.id === props.targetId) ??
      scannable.value.find((t) => t.id === targets.activeId) ??
      scannable.value[0]

    const names = available.value.map((e) => e.name)

    targetId.value = preferred ? String(preferred.id) : ''
    url.value = defaultUrl(preferred)
    selectedEngines.value = names.length ? DEFAULT_ENGINES.filter((name) => names.includes(name)) : [...DEFAULT_ENGINES]
    severities.value = []
    tags.value = ''
    depth.value = '3'
    maxPages.value = '100'
    concurrency.value = '10'
    followRedirects.value = false
    recordHistory.value = false
    headers.value = ''
    error.value = ''
    environment.value = ''
    void loadEnvironments()
  }

  watch(
    () => props.open,
    (open) => {
      if (open) {
        reset()
      }
    },
    { immediate: true },
  )

  watch(
    () => scannable.value.length,
    () => {
      if (!target.value && scannable.value[0]) {
        targetId.value = String(scannable.value[0].id)
      }
    },
  )

  watch(targetId, () => {
    url.value = defaultUrl(target.value)
    error.value = ''
  })

  async function submit(): Promise<void> {
    if (!canSubmit.value || !target.value) {
      return
    }

    submitting.value = true
    error.value = ''

    try {
      const scan = await scans.create({
        target_id: target.value.id,
        environment_id: environment.value ? Number(environment.value) : null,
        url: url.value.trim(),
        config: {
          engines: selectedEngines.value,
          crawl: { depth: toInt(depth.value, 3), max_pages: toInt(maxPages.value, 100) },
          signatures: {
            ids: [],
            tags: tags.value.split(',').map((tag) => tag.trim()).filter(Boolean),
            severities: severities.value,
          },
          http: {
            concurrency: toInt(concurrency.value, 10),
            timeout: 15,
            follow_redirects: followRedirects.value,
            record_history:   recordHistory.value,
            headers: parseHeaders(headers.value),
          },
        },
      })

      ui.notify(`Scan #${scan.id} queued for ${target.value.identifier}`)
      close()
      await router.push('/scans')
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : 'Could not start the scan'
    } finally {
      submitting.value = false
    }
  }

  return {
    SEVERITIES,
    targetId,
    url,
    selectedEngines,
    severities,
    tags,
    depth,
    maxPages,
    concurrency,
    followRedirects,
    recordHistory,
    headers,
    environment,
    environmentOptions,
    error,
    submitting,
    available,
    scannable,
    targetOptions,
    target,
    canSubmit,
    close,
    submit,
  }
}

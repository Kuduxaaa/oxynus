<script setup lang="ts">
/**
 * "New scan" modal — queues a scan of a target through the scans store.
 *
 * Picks the engines, narrows the signatures by severity and tag, and tunes
 * crawl depth and HTTP behaviour. Backend refusals (an out-of-scope start
 * URL, for instance) are shown inline. Two-way bound via `v-model:open`.
 */
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PModal from '../atoms/PModal.vue'
import PFormField from '../atoms/PFormField.vue'
import PInput from '../atoms/PInput.vue'
import PSelect from '../atoms/PSelect.vue'
import PTextarea from '../atoms/PTextarea.vue'
import PToggle from '../atoms/PToggle.vue'
import PFilterChip from '../atoms/PFilterChip.vue'
import PButton from '../atoms/PButton.vue'
import { useScansStore } from '@/stores/scans'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import type { EngineInfo, Severity } from '@/api/types'
import type { Target } from '@/types'

interface Props {
  open: boolean
  targetId?: number
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const scans = useScansStore()
const targets = useTargetsStore()
const ui = useUiStore()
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
const headers = ref<string>('')
const error = ref<string>('')
const submitting = ref<boolean>(false)

const available = computed<EngineInfo[]>(() => scans.engines)

const scannable = computed<Target[]>(() => targets.items.filter((t) => !t.is_wildcard))

const targetOptions = computed(() =>
  scannable.value.map((t) => ({ value: String(t.id), label: t.identifier })),
)

const target = computed<Target | undefined>(() => scannable.value.find((t) => String(t.id) === targetId.value))

const canSubmit = computed<boolean>(
  () => !!target.value && url.value.trim() !== '' && selectedEngines.value.length > 0 && !submitting.value,
)

function defaultUrl(t: Target | undefined): string {
  return t ? `https://${t.identifier}/` : ''
}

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
  headers.value = ''
  error.value = ''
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

function toggle<T>(list: T[], value: T): T[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value]
}

/**
 * Parse "Name: value" lines into a header map.
 */
function parseHeaders(text: string): Record<string, string> {
  const result: Record<string, string> = {}

  for (const line of text.split('\n')) {
    const index = line.indexOf(':')

    if (index <= 0) {
      continue
    }

    const name = line.slice(0, index).trim()
    const value = line.slice(index + 1).trim()

    if (name) {
      result[name] = value
    }
  }

  return result
}

function toInt(value: string, fallback: number): number {
  const parsed = Number.parseInt(value, 10)

  return Number.isFinite(parsed) ? parsed : fallback
}

function close(): void {
  emit('update:open', false)
}

async function submit(): Promise<void> {
  if (!canSubmit.value || !target.value) {
    return
  }

  submitting.value = true
  error.value = ''

  try {
    const scan = await scans.create({
      target_id: target.value.id,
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
</script>

<template>
  <PModal
    :open="open"
    title="New scan"
    description="Crawl a target and run signatures against what it finds. Requests stay inside the vault scope."
    size="md"
    @update:open="(v: boolean) => emit('update:open', v)"
  >
    <PFormField
      label="Target"
      required
      :hint="scannable.length ? undefined : 'Wildcard targets cannot be scanned directly. Add a concrete host first.'"
    >
      <PSelect v-model="targetId" :options="targetOptions" :disabled="!scannable.length" />
    </PFormField>

    <PFormField label="Start URL" required hint="Where the crawler begins. Must be in scope.">
      <PInput v-model="url" placeholder="https://api.example.com/" mono type="url" />
    </PFormField>

    <PFormField label="Engines" required>
      <div class="p-new-scan__chips">
        <PFilterChip
          v-for="engine in available"
          :key="engine.name"
          :active="selectedEngines.includes(engine.name)"
          :title="engine.description"
          @click="selectedEngines = toggle(selectedEngines, engine.name)"
        >{{ engine.title }}</PFilterChip>

        <span v-if="!available.length" class="p-new-scan__muted">
          No engines reported by the backend.
        </span>
      </div>
    </PFormField>

    <PFormField label="Severities" hint="Run only signatures of these severities. None selected runs all of them.">
      <div class="p-new-scan__chips">
        <PFilterChip
          v-for="sev in SEVERITIES"
          :key="sev"
          :active="severities.includes(sev)"
          @click="severities = toggle(severities, sev)"
        >{{ sev }}</PFilterChip>
      </div>
    </PFormField>

    <PFormField label="Tags" hint="Optional, comma separated. e.g., sqli, xss">
      <PInput v-model="tags" placeholder="sqli, xss" mono />
    </PFormField>

    <div class="p-new-scan__grid">
      <PFormField label="Crawl depth">
        <PInput v-model="depth" type="number" mono />
      </PFormField>

      <PFormField label="Max pages">
        <PInput v-model="maxPages" type="number" mono />
      </PFormField>

      <PFormField label="Concurrency">
        <PInput v-model="concurrency" type="number" mono />
      </PFormField>
    </div>

    <div class="p-new-scan__toggle-row">
      <PToggle v-model="followRedirects" />
      <span>Follow redirects</span>
    </div>

    <PFormField label="Extra headers" hint="Optional. One per line as Name: value. Sent with every request.">
      <PTextarea v-model="headers" :rows="3" mono placeholder="Authorization: Bearer …" />
    </PFormField>

    <p v-if="error" class="p-new-scan__error">{{ error }}</p>

    <template #footer>
      <PButton variant="ghost" @click="close">Cancel</PButton>
      <PButton variant="accent" :disabled="!canSubmit" @click="submit">
        {{ submitting ? 'Starting…' : 'Start scan' }}
      </PButton>
    </template>
  </PModal>
</template>

<style scoped>
.p-new-scan__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.p-new-scan__muted {
  font-size: var(--t-sm);
  color: var(--fg-subtle);
}

.p-new-scan__grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.p-new-scan__toggle-row {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: var(--t-sm);
  color: var(--fg);
}

.p-new-scan__error {
  margin: 0;
  padding: 8px 10px;
  font-size: var(--t-sm);
  line-height: 1.5;
  color: var(--err);
  background: var(--sev-critical-bg);
  border-radius: var(--r-2);
}
</style>

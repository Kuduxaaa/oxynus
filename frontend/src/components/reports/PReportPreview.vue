<script setup lang="ts">
/**
 * The report as its HTML page renders, in the chosen view. The page is
 * shown in a sandboxed frame that allows nothing (no script, no
 * navigation, no same origin), on top of the page's own no-script
 * policy. It renders as written; exports apply the redaction policy.
 * It follows changes to the report.
 */

import { onBeforeUnmount, ref, watch } from 'vue'
import { reportsApi } from '@/api/resources'
import type { Report, ReportRender, ReportView } from '@/api/reportTypes'
import { formatBytes } from '@/utils/format'

interface Props {
  report: Report
  view:   ReportView
}

const props = defineProps<Props>()

const rendered = ref<ReportRender | null>(null)
const loading = ref<boolean>(false)
const error = ref<string>('')

let timer: number | undefined
let latest = 0

async function load(): Promise<void> {
  const ticket = ++latest

  loading.value = true

  try {
    const result = await reportsApi.render(props.report.vault_id, props.report.id, 'html', props.view)

    if (ticket === latest) {
      rendered.value = result
      error.value = ''
    }
  } catch (failure) {
    if (ticket === latest) {
      error.value = failure instanceof Error ? failure.message : String(failure)
    }
  } finally {
    if (ticket === latest) {
      loading.value = false
    }
  }
}

watch(() => props.view, () => void load(), { immediate: true })

watch(() => [props.report.updated_at, props.report.sections.map((section) => section.updated_at).join()], () => {
  window.clearTimeout(timer)
  timer = window.setTimeout(() => void load(), 600)
})

onBeforeUnmount(() => window.clearTimeout(timer))
</script>

<template>
  <section class="p-preview" aria-label="Preview">
    <div class="p-preview__bar">
      <span>{{ view === 'executive' ? 'Executive view' : 'Technical view' }} · as written; exports mask credentials by policy</span>
      <span v-if="rendered" class="p-preview__sum" :title="`SHA-256 ${rendered.checksum}`">{{ formatBytes(rendered.size) }} · {{ rendered.checksum.slice(0, 8) }}</span>
      <button type="button" :disabled="loading" @click="load">{{ loading ? 'Rendering…' : 'Refresh' }}</button>
    </div>

    <p v-if="error" class="p-preview__error" role="alert">{{ error }}</p>

    <div class="p-preview__stage" :aria-busy="loading">
      <iframe v-if="rendered" class="p-preview__frame" sandbox="" :srcdoc="rendered.content" title="Report preview" referrerpolicy="no-referrer" />
      <p v-else-if="loading" class="p-preview__wait">Rendering…</p>
    </div>
  </section>
</template>

<style scoped>
.p-preview {
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-preview__bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 20px;
  font-size: 12px;
  color: var(--fg-faint);
  box-shadow: inset 0 -1px 0 var(--line-soft);
}

.p-preview__bar > span:first-child {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.p-preview__sum {
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.p-preview__bar button {
  font-weight: 600;
  color: var(--fg-subtle);
}

.p-preview__bar button:hover:not(:disabled) {
  color: var(--fg);
}

.p-preview__error {
  margin: 12px 20px 0;
  font-size: 12.5px;
  color: var(--err);
}

.p-preview__stage {
  flex: 1;
  min-height: 0;
  display: flex;
  padding: 20px;
  background: var(--bg-sunken);
}

.p-preview__frame {
  flex: 1;
  width: 100%;
  max-width: 900px;
  margin: 0 auto;
  border: 0;
  border-radius: var(--r-2);
  background: var(--fg);
  box-shadow: var(--shadow-2);
}

.p-preview__wait {
  margin: auto;
  font-size: 13px;
  color: var(--fg-faint);
}
</style>

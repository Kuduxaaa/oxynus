<script setup lang="ts">
/**
 * Export menu of the open report, in the chosen view: Markdown, an HTML
 * page, or PDF through the print dialog, under the export redaction
 * policy (see `useReportExport`), and the report formats enabled
 * plugins add. When the backend refuses because of blocking errors, they
 * are listed with "Export anyway".
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { PluginContribution } from '@/api/pluginTypes'
import type { Report, ReportView } from '@/api/reportTypes'
import { useReportExport, type ReportExportKind } from '@/composables/useReportExport'
import { usePluginsStore } from '@/stores/plugins'
import { EXPORT_FORMATS } from '@/utils/reports/kinds'
import type { IssueTarget } from '@/utils/reports/validation'
import PReportConfirm from './PReportConfirm.vue'

interface Props {
  report: Report
  view:   ReportView
  flush:  () => Promise<void>
}

const props = defineProps<Props>()

const emit = defineEmits<{ go: [target: IssueTarget] }>()

const exporter = useReportExport()
const plugins = usePluginsStore()

const refused = computed<boolean>({
  get: () => exporter.refusal.value !== null,
  set: (open) => !open && (exporter.refusal.value = null),
})

function run(kind: ReportExportKind): void {
  void exporter.run(kind, { report: props.report, view: props.view, flush: props.flush })
}

function runPlugin(format: PluginContribution): void {
  void exporter.runPlugin(format, { report: props.report, view: props.view, flush: props.flush })
}

function opened(open: boolean): void {
  if (open) {
    void exporter.ensurePolicy()
    void plugins.ensure()
  }
}

async function anyway(): Promise<void> {
  const retry = exporter.refusal.value?.retry

  exporter.refusal.value = null
  await retry?.()
}
</script>

<template>
  <DropdownMenu @update:open="opened">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-report-export" :disabled="exporter.busy.value" :aria-busy="exporter.busy.value">
        <PIcon name="download" :size="13" />
        Export
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" :side-offset="6" class="w-64">
      <DropdownMenuLabel class="p-report-export__label">{{ view === 'executive' ? 'Executive view' : 'Technical view' }}</DropdownMenuLabel>
      <DropdownMenuItem v-for="format in EXPORT_FORMATS" :key="format.kind" @select="run(format.kind)">{{ format.label }}</DropdownMenuItem>

      <template v-if="plugins.reportFormats.length">
        <DropdownMenuSeparator class="bg-hair" />
        <DropdownMenuLabel class="p-report-export__label">Plugins</DropdownMenuLabel>
        <DropdownMenuItem v-for="format in plugins.reportFormats" :key="`${format.plugin}:${format.id}`" @select="runPlugin(format)">
          {{ format.label }}
          <span class="p-report-export__by">{{ format.plugin_name }}</span>
        </DropdownMenuItem>
      </template>

      <DropdownMenuSeparator class="bg-hair" />
      <DropdownMenuCheckboxItem v-if="exporter.canReveal.value" v-model="exporter.reveal.value" @select.prevent>Include credentials</DropdownMenuCheckboxItem>
      <p v-else class="p-report-export__hint">Credentials are masked in exports (Settings › Privacy). Exports are validated first.</p>
    </DropdownMenuContent>
  </DropdownMenu>

  <PReportConfirm
    v-model:open="refused"
    title="Export refused"
    description="The report has blocking problems. Fix them, or export it as it is."
    :issues="exporter.refusal.value?.errors ?? []"
    @go="(target) => emit('go', target)"
  >
    <template #actions>
      <PButton variant="ghost" size="md" @click="anyway">Export anyway</PButton>
      <PButton variant="primary" size="md" @click="refused = false">Fix first</PButton>
    </template>
  </PReportConfirm>
</template>

<style scoped>
.p-report-export {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 10px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--fg-muted);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-report-export:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}

.p-report-export__label {
  font-size: 11px;
  font-weight: 600;
  color: var(--fg-faint);
}

.p-report-export__by {
  margin-left: auto;
  padding-left: 12px;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-report-export__hint {
  margin: 0;
  padding: 6px 8px 4px;
  font-size: 11.5px;
  line-height: 1.45;
  color: var(--fg-faint);
}
</style>

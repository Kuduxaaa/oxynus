<script setup lang="ts">
/**
 * Report Studio: reports built from the vault's own research. The
 * sidebar lists them by status; the sheet shows the open report, or the
 * template gallery when none is open. `?report=` opens a report.
 */

import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PReportNew from '@/components/reports/PReportNew.vue'
import PReportStudio from '@/components/reports/PReportStudio.vue'
import PReportsEmpty from '@/components/reports/PReportsEmpty.vue'
import PReportsSidebar from '@/components/reports/PReportsSidebar.vue'
import type { ReportTemplateName } from '@/api/reportTypes'
import { useFindingsStore } from '@/stores/findings'
import { useContextPart } from '@/composables/useWorkspaceContext'
import { titledItem } from '@/utils/agent/contextParts'
import { maskText } from '@/utils/secrets'
import { useReportsStore } from '@/stores/reports'

const route = useRoute()
const router = useRouter()
const reports = useReportsStore()
const findings = useFindingsStore()

const creating = ref<boolean>(false)

useContextPart('reports', () => (reports.active
  ? { page: 'reports/editor', open: [{ kind: 'report', id: reports.active.id }], state: { title: maskText(reports.active.title), status: reports.active.status, audience: reports.active.audience } }
  : { visible: { items: reports.reports.slice(0, 50).map((item) => titledItem('report', item.id, item.title, { status: item.status })), total: reports.reports.length } }))
const startTemplate = ref<ReportTemplateName | null>(null)

function openFromRoute(): void {
  const id = Number(route.query.report)

  if (Number.isInteger(id) && id > 0 && reports.active?.id !== id) {
    void reports.open(id)
  }
}

function start(template: ReportTemplateName | null): void {
  startTemplate.value = template
  creating.value = true
}

onMounted(() => {
  void reports.load()
  void reports.loadTemplates()

  if (!findings.items.length) {
    void findings.load().catch(() => undefined)
  }

  openFromRoute()
})

watch(() => route.query.report, openFromRoute)

watch(() => reports.active?.id, (id) => {
  const current = route.query.report ? Number(route.query.report) : undefined

  if (id !== current) {
    const { report: _report, ...query } = route.query

    void router.replace({ query: id === undefined ? query : { ...query, report: String(id) } })
  }
})
</script>

<template>
  <PReportsSidebar @new="start(null)" />

  <PMainPanel>
    <PReportStudio v-if="reports.active" :key="reports.active.id" :report="reports.active" />

    <div v-else-if="reports.opening" class="p-reports-wait" aria-busy="true">Opening report…</div>

    <PReportsEmpty v-else @start="start" />
  </PMainPanel>

  <PReportNew v-model:open="creating" :template="startTemplate" />
</template>

<style scoped>
.p-reports-wait {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  color: var(--fg-faint);
}
</style>

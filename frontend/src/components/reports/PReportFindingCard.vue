<script setup lang="ts">
/**
 * The live finding of a finding section: severity, status, CVSS as
 * stored, CWE / CVE and asset, description, steps to reproduce and
 * remediation, and the evidence requests (each opens in History). It is
 * read from the finding on every view; Refresh takes the title from the
 * finding again and adds requests newly linked to it. Rejected and
 * unconfirmed findings are called out, a deleted one is shown missing.
 */

import { computed, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import PStatusPill from '@/components/atoms/PStatusPill.vue'
import PNoteMarkdown from '@/components/notes/PNoteMarkdown.vue'
import type { Report, ReportSection } from '@/api/reportTypes'
import { useEvidenceRequests } from '@/composables/useEvidenceRequests'
import { useOpenObject } from '@/composables/useOpenObject'
import { useFindingsStore } from '@/stores/findings'
import { useReportsStore } from '@/stores/reports'
import { useUiStore } from '@/stores/ui'
import type { FindingStatus } from '@/types'
import { parseMarkdown } from '@/utils/notes/markdown'
import { findingReview, stepsMarkdown } from '@/utils/reports/finding'

interface Props {
  report:  Report
  section: ReportSection
}

const props = defineProps<Props>()

const findings = useFindingsStore()
const reports = useReportsStore()
const ui = useUiStore()
const openObject = useOpenObject()

const expanded = ref<boolean>(false)
const refreshing = ref<boolean>(false)

const live = computed(() => props.section.finding)
const full = computed(() => findings.items.find((finding) => finding.id === props.section.finding_id) ?? null)
const review = computed(() => findingReview(live.value?.status ?? 'new'))
const status = computed<FindingStatus>(() => (live.value?.status ?? 'new').toUpperCase() as FindingStatus)
const vaultId = computed<number>(() => props.report.vault_id)
const evidenceIds = computed<number[]>(() => props.section.evidence_flow_ids)
const evidence = useEvidenceRequests(vaultId, evidenceIds)

const description = computed(() => parseMarkdown(full.value?.description ?? ''))
const steps = computed(() => parseMarkdown(full.value?.poc ? stepsMarkdown(full.value.poc) : ''))
const remediation = computed(() => parseMarkdown(full.value?.remediation ?? ''))
const more = computed<boolean>(() => Boolean(full.value?.poc || full.value?.remediation))
const noLinks = new Map()

async function refresh(): Promise<void> {
  refreshing.value = true

  try {
    const before = props.section.evidence_flow_ids.length
    const section = await reports.refreshSection(props.section.id)
    const added = section.evidence_flow_ids.length - before

    void findings.load().catch(() => undefined)
    ui.notify(added > 0 ? `Refreshed; ${added} new evidence ${added === 1 ? 'request' : 'requests'}` : 'Refreshed from the finding')
  } catch (failure) {
    ui.fail(failure)
  } finally {
    refreshing.value = false
  }
}
</script>

<template>
  <section v-if="live && !live.exists" class="p-fcard is-missing" aria-label="Finding">
    <p><strong>This finding was deleted.</strong> The section keeps its own text; remove it or exclude it from the report.</p>
  </section>

  <section v-else-if="live" class="p-fcard" :class="`is-${review}`" aria-label="Finding, read live">
    <header class="p-fcard__head">
      <PSeverityBadge :level="live.severity as 'info'" size="lg" />
      <PStatusPill :status="status" />
      <span v-if="live.cvss_score" class="p-fcard__tag">CVSS {{ live.cvss_score }}</span>
      <span v-if="full?.cwe_id" class="p-fcard__tag">{{ full.cwe_id }}</span>
      <span v-if="full?.cve_id" class="p-fcard__tag">{{ full.cve_id }}</span>

      <span class="p-fcard__tools">
        <button v-if="!report.locked" type="button" :disabled="refreshing" title="Take the title from the finding and add newly linked requests" @click="refresh">
          <PIcon name="refresh" :size="12" />{{ refreshing ? 'Refreshing…' : 'Refresh' }}
        </button>
        <button type="button" @click="openObject('finding', live.id)"><PIcon name="external" :size="12" />Open finding</button>
      </span>
    </header>

    <p v-if="review === 'rejected'" class="p-fcard__flag" role="note">
      Marked {{ live.status.replace('_', ' ') }}. Export and finalising are blocked while it is included; exclude the section or change the finding's status.
    </p>
    <p v-else-if="review === 'unvalidated'" class="p-fcard__flag is-soft" role="note">
      Not validated yet ({{ live.status }}). Confirm it on the Findings page before the report goes out.
    </p>

    <p v-if="full?.affected_url" class="p-fcard__asset">
      <span>Asset</span>
      <code>{{ full.affected_url }}</code>
      <code v-if="full.affected_parameter">{{ full.affected_parameter }}</code>
    </p>

    <div v-if="description.length" class="p-fcard__field">
      <h4>Description</h4>
      <PNoteMarkdown :blocks="description" :reveal="false" :links="noLinks" readonly />
    </div>

    <template v-if="expanded">
      <div v-if="steps.length" class="p-fcard__field">
        <h4>Steps to reproduce</h4>
        <PNoteMarkdown :blocks="steps" :reveal="false" :links="noLinks" readonly />
      </div>

      <div v-if="remediation.length" class="p-fcard__field">
        <h4>Remediation</h4>
        <PNoteMarkdown :blocks="remediation" :reveal="false" :links="noLinks" readonly />
      </div>
    </template>

    <button v-if="more" type="button" class="p-fcard__more" :aria-expanded="expanded" @click="expanded = !expanded">
      {{ expanded ? 'Show less' : 'Show steps and remediation' }}
    </button>

    <div class="p-fcard__evidence">
      <h4>Evidence requests <span>{{ section.evidence_flow_ids.length }}</span></h4>
      <p v-if="!section.evidence_flow_ids.length" class="p-fcard__none">None linked. Reference requests in the finding or a note about it, then Refresh.</p>
      <ul v-else>
        <li v-for="item in evidence.items.value" :key="item.id" :class="{ 'is-gone': !item.exists }">
          <template v-if="item.flow">
            <span class="p-fcard__method">{{ item.flow.method }}</span>
            <span class="p-fcard__url">{{ item.flow.host }}{{ item.flow.path }}</span>
            <span class="p-fcard__code">{{ item.flow.status_code ?? '—' }}</span>
          </template>
          <span v-else class="p-fcard__url">Request {{ item.id }}{{ item.exists ? '' : ' (deleted)' }}</span>
          <button v-if="item.exists" type="button" @click="openObject('flow', item.id)">Open in History</button>
        </li>
      </ul>
    </div>

    <p class="p-fcard__foot">Read live from the finding; edit it on the Findings page. The text below belongs to this report.</p>
  </section>
</template>

<style scoped src="./finding-card.css"></style>

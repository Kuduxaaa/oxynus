<script setup lang="ts">
/**
 * Right-side finding inspector — overview / evidence / fix / timeline tabs.
 *
 * Reads the inspected finding from the store and renders nothing when no
 * finding is selected. Triage actions (validate, report, severity and status
 * changes, delete) go straight to the findings store.
 */
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '../atoms/PIcon.vue'
import PIconButton from '../atoms/PIconButton.vue'
import PSeverityBadge from '../atoms/PSeverityBadge.vue'
import PStatusPill from '../atoms/PStatusPill.vue'
import PCodeBlock from '../atoms/PCodeBlock.vue'
import PButton from '../atoms/PButton.vue'
import PResizeHandle from '../atoms/PResizeHandle.vue'
import PSelect from '../atoms/PSelect.vue'
import PKeyValue from '../molecules/PKeyValue.vue'
import PMessageView from '@/components/proxy/message/PMessageView.vue'
import { useResizable } from '@/composables/useResizable'
import { useFindingsStore, type FindingPatch } from '@/stores/findings'
import { useScansStore } from '@/stores/scans'
import { useTemplatesStore } from '@/stores/templates'
import { useUiStore } from '@/stores/ui'
import { fmtRel } from '@/utils/time'
import type { EvidenceMatch, Finding, FindingStatus, Severity } from '@/types'
import { maskText, maskUrl } from '@/utils/secrets'

type InspectorTab = 'overview' | 'evidence' | 'remediation' | 'history'

interface Reference {
  label: string
  href: string
}

interface TimelineEvent {
  at: Date
  who: string
  text: string
}

const panel = useResizable('finding-inspector', { initial: 520, min: 400, max: 900 })

const findings = useFindingsStore()
const scans = useScansStore()
const templates = useTemplatesStore()
const ui = useUiStore()
const router = useRouter()

const tab = ref<InspectorTab>('overview')
const busy = ref<boolean>(false)
const confirmingDelete = ref<boolean>(false)

const TABS: { id: InspectorTab; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'evidence', label: 'Evidence' },
  { id: 'remediation', label: 'Fix' },
  { id: 'history', label: 'Timeline' },
]

const SEVERITY_OPTIONS = [
  { value: 'CRITICAL', label: 'Critical' },
  { value: 'HIGH', label: 'High' },
  { value: 'MEDIUM', label: 'Medium' },
  { value: 'LOW', label: 'Low' },
  { value: 'INFO', label: 'Info' },
]

const STATUS_OPTIONS = [
  { value: 'NEW', label: 'New' },
  { value: 'TRIAGING', label: 'Triaging' },
  { value: 'VALIDATED', label: 'Validated' },
  { value: 'REPORTED', label: 'Reported' },
  { value: 'ACCEPTED', label: 'Accepted' },
  { value: 'RESOLVED', label: 'Resolved' },
  { value: 'DUPLICATE', label: 'Duplicate' },
  { value: 'FALSE_POSITIVE', label: 'False positive' },
  { value: 'WONT_FIX', label: "Won't fix" },
]

const finding = computed<Finding | null>(() => findings.inspected)

const matches = computed<EvidenceMatch[]>(() => finding.value?.evidence?.matches ?? [])
const totalMatches = computed<number>(() => finding.value?.evidence?.total_matches ?? matches.value.length)

const hasEvidence = computed<boolean>(() => matches.value.length > 0 || !!finding.value?.poc)

/**
 * External references derived from the finding's CWE and CVE identifiers.
 */
const references = computed<Reference[]>(() => {
  const refs: Reference[] = []
  const cwe = finding.value?.cwe_id?.match(/\d+/)?.[0]
  const cve = finding.value?.cve_id

  if (cwe) {
    refs.push({ label: `CWE-${cwe}`, href: `https://cwe.mitre.org/data/definitions/${cwe}.html` })
  }

  if (cve) {
    refs.push({ label: cve, href: `https://nvd.nist.gov/vuln/detail/${encodeURIComponent(cve)}` })
  }

  return refs
})

/**
 * Timeline built from the timestamps the backend records, newest first.
 */
const timeline = computed<TimelineEvent[]>(() => {
  const f = finding.value

  if (!f) {
    return []
  }

  const source = f.scan_id !== null ? `scan #${f.scan_id}` : 'manual'
  const events: TimelineEvent[] = [{ at: f.created_at, who: source, text: 'Finding recorded' }]

  if (f.updated_at && f.updated_at.getTime() - f.created_at.getTime() > 1000) {
    events.push({ at: f.updated_at, who: 'triage', text: `Last updated · status ${statusLabel(f.status)}` })
  }

  if (f.reported_at) {
    events.push({ at: f.reported_at, who: 'triage', text: 'Marked as reported' })
  }

  return events.sort((a, b) => b.at.getTime() - a.at.getTime())
})

watch(
  () => findings.inspectedId,
  () => {
    confirmingDelete.value = false
  },
)

function statusLabel(status: FindingStatus): string {
  return status.replace(/_/g, ' ').toLowerCase()
}

/**
 * Request line shown as the evidence pane title.
 */
function matchTitle(match: EvidenceMatch, index: number): string {
  return `#${index + 1} · ${match.method ?? 'GET'} ${match.status_code ?? ''}`.trim()
}

/**
 * Plain-text body of one evidence match.
 */
function matchBody(match: EvidenceMatch): string {
  const lines = [`${match.method ?? 'GET'} ${match.url ?? '—'}`]

  if (match.status_code !== null && match.status_code !== undefined) {
    lines.push(`HTTP ${match.status_code}`)
  }

  if (match.payload) {
    lines.push('', `payload: ${match.payload}`)
  }

  for (const [name, value] of Object.entries(match.payloads ?? {})) {
    lines.push(`${name}: ${value}`)
  }

  return lines.join('\n')
}

function extractedEntries(match: EvidenceMatch): [string, string][] {
  return Object.entries(match.extracted ?? {}).map(([key, value]) => [
    key,
    typeof value === 'string' ? value : JSON.stringify(value),
  ])
}

function close(): void {
  findings.inspect(null)
}

/**
 * Apply a triage change and surface failures as a toast.
 */
async function patch(change: FindingPatch, message?: string): Promise<void> {
  if (!finding.value || busy.value) {
    return
  }

  busy.value = true

  try {
    await findings.update(finding.value.id, change)

    if (message) {
      ui.notify(message)
    }
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
  }
}

function setSeverity(value: string): void {
  void patch({ severity: value as Severity })
}

function setStatus(value: string): void {
  void patch({ status: value as FindingStatus })
}

function retest(): void {
  if (finding.value) {
    ui.open('scan', { targetId: finding.value.target_id })
  }
}

/**
 * Open the signature that produced this finding in the signatures view.
 */
async function viewTemplate(): Promise<void> {
  const pk = finding.value?.signature_pk

  if (pk === null || pk === undefined) {
    return
  }

  try {
    if (!templates.loaded) {
      await templates.load()
    }

    await templates.setActive(String(pk))
    await router.push('/signatures')
  } catch (error) {
    ui.fail(error)
  }
}

async function viewScan(): Promise<void> {
  const scanId = finding.value?.scan_id

  if (scanId === null || scanId === undefined) {
    return
  }

  try {
    await router.push('/scans')
    await scans.open(scanId)
  } catch (error) {
    ui.fail(error)
  }
}

async function remove(): Promise<void> {
  if (!finding.value || busy.value) {
    return
  }

  busy.value = true

  try {
    await findings.remove(finding.value.id)
    ui.notify('Finding deleted')
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
    confirmingDelete.value = false
  }
}
</script>

<template>
  <Transition name="p-finding-inspector">
    <aside
      v-if="finding"
      class="p-finding-inspector"
      :class="{ 'is-dragging': panel.dragging.value }"
      :style="{ width: `${panel.width.value}px` }">
    <PResizeHandle :panel="panel" edge="start" label="Resize finding inspector" />

    <header class="p-finding-inspector__head">
      <PSeverityBadge :level="finding.severity" />

      <div class="p-finding-inspector__head-body">
        <div class="p-finding-inspector__title">{{ finding.title }}</div>

        <div class="p-finding-inspector__meta">
          <PStatusPill :status="finding.status" />

          <template v-if="finding.cwe_id">
            <span class="p-finding-inspector__cwe">{{ finding.cwe_id }}</span>
            <span>·</span>
          </template>

          <template v-if="finding.cvss_score">
            <span class="p-finding-inspector__cvss">CVSS {{ finding.cvss_score }}</span>
            <span>·</span>
          </template>

          <template v-if="finding.target_identifier">
            <span class="p-finding-inspector__cwe">{{ finding.target_identifier }}</span>
            <span>·</span>
          </template>

          <span>created {{ fmtRel(finding.created_at) }}</span>
        </div>
      </div>

      <PIconButton tooltip="Close" shortcut="esc" tooltip-position="left" @click="close">
        <PIcon name="close" :size="14" />
      </PIconButton>
    </header>

    <div class="p-finding-inspector__tabs">
      <button
        v-for="t in TABS"
        :key="t.id"
        type="button"
        class="p-finding-inspector__tab"
        :class="{ 'is-active': tab === t.id }"
        @click="tab = t.id"
      >
        {{ t.label }}
      </button>
    </div>

    <div class="p-finding-inspector__body">
      <template v-if="tab === 'overview'">
        <div class="p-finding-inspector__stats">
          <PKeyValue label="Severity" :value="finding.severity" />
          <PKeyValue label="CVSS" :value="finding.cvss_score ?? '—'" divider />
          <PKeyValue label="CWE" :value="finding.cwe_id ?? '—'" />
          <PKeyValue label="Status" :value="statusLabel(finding.status)" divider />
        </div>

        <div class="p-finding-inspector__block">
          <div class="label">Triage</div>

          <div class="p-finding-inspector__triage">
            <PSelect
              :model-value="finding.severity"
              :options="SEVERITY_OPTIONS"
              :disabled="busy"
              size="sm"
              @update:model-value="setSeverity"
            />

            <PSelect
              :model-value="finding.status"
              :options="STATUS_OPTIONS"
              :disabled="busy"
              size="sm"
              @update:model-value="setStatus"
            />
          </div>
        </div>

        <div class="p-finding-inspector__block">
          <div class="label">Description</div>
          <p v-if="finding.description" class="p-finding-inspector__prose">{{ finding.description }}</p>
          <p v-else class="p-finding-inspector__muted">No description recorded.</p>
        </div>

        <div v-if="finding.affected_url" class="p-finding-inspector__block">
          <div class="label">Affected URL</div>
          <PCodeBlock>{{ maskUrl(finding.affected_url) }}</PCodeBlock>
        </div>

        <div v-if="finding.affected_parameter" class="p-finding-inspector__block">
          <div class="label">Parameter</div>
          <code class="p-finding-inspector__param">{{ finding.affected_parameter }}</code>
        </div>

        <div class="p-finding-inspector__block">
          <div class="label">Detected by</div>

          <div class="p-finding-inspector__signature">
            <PIcon name="signature" :size="14" />
            <span class="p-finding-inspector__sig-id">{{ finding.signature_id ?? 'Recorded manually' }}</span>
            <span class="p-finding-inspector__spacer" />

            <button
              v-if="finding.scan_id !== null"
              type="button"
              class="p-finding-inspector__view-template"
              @click="viewScan"
            >
              scan #{{ finding.scan_id }} <PIcon name="arrow-right" :size="10" />
            </button>

            <button
              v-if="finding.signature_pk !== null"
              type="button"
              class="p-finding-inspector__view-template"
              @click="viewTemplate"
            >
              view template <PIcon name="arrow-right" :size="10" />
            </button>
          </div>
        </div>
      </template>

      <template v-if="tab === 'evidence'">
        <p v-if="!hasEvidence" class="p-finding-inspector__muted">
          No evidence recorded for this finding.
        </p>

        <template v-if="matches.length">
          <div class="label">
            Matched requests
            <template v-if="totalMatches > matches.length"> · {{ matches.length }} of {{ totalMatches }}</template>
          </div>

          <div class="p-finding-inspector__evidence">
            <div v-for="(match, i) in matches" :key="i" class="p-finding-inspector__match">
              <div class="p-finding-inspector__message">
                <PMessageView
                  :label="matchTitle(match, i)"
                  :head="matchBody(match)"
                  :marks="match.payload ? [match.payload] : []"
                />
              </div>

              <div v-if="extractedEntries(match).length" class="p-finding-inspector__extract">
                <div v-for="[key, value] in extractedEntries(match)" :key="key">
                  <span class="p-finding-inspector__extract-key">{{ key }}</span> =
                  <span class="p-finding-inspector__extract-val">{{ value }}</span>
                </div>
              </div>
            </div>
          </div>
        </template>

        <div v-if="finding.poc" class="p-finding-inspector__block">
          <div class="label">Reproduction</div>
          <PCodeBlock multiline>{{ maskText(finding.poc) }}</PCodeBlock>
        </div>
      </template>

      <template v-if="tab === 'remediation'">
        <div class="p-finding-inspector__block">
          <div class="label">Suggested fix</div>
          <p v-if="finding.remediation" class="p-finding-inspector__prose">{{ finding.remediation }}</p>
          <p v-else class="p-finding-inspector__muted">No remediation recorded.</p>
        </div>

        <div v-if="references.length" class="p-finding-inspector__block">
          <div class="label">References</div>

          <a
            v-for="r in references"
            :key="r.href"
            :href="r.href"
            target="_blank"
            rel="noopener noreferrer"
            class="p-finding-inspector__ref"
          >
            <PIcon name="external" :size="11" />
            <span class="p-finding-inspector__ref-label">{{ r.label }}</span>
            <span class="p-finding-inspector__ref-url">{{ r.href.replace(/^https:\/\//, '') }}</span>
          </a>
        </div>
      </template>

      <template v-if="tab === 'history'">
        <ol class="p-finding-inspector__timeline">
          <li v-for="(e, i) in timeline" :key="i" class="p-finding-inspector__t-row">
            <span class="p-finding-inspector__t-when">{{ fmtRel(e.at) }}</span>
            <span class="p-finding-inspector__t-dot" />

            <div class="p-finding-inspector__t-body">
              <div class="p-finding-inspector__t-text">{{ e.text }}</div>
              <div class="p-finding-inspector__t-who">{{ e.who }} · {{ e.at.toLocaleString() }}</div>
            </div>
          </li>
        </ol>
      </template>
    </div>

    <footer class="p-finding-inspector__foot">
      <template v-if="confirmingDelete">
        <span class="p-finding-inspector__confirm">Delete this finding?</span>
        <span class="p-finding-inspector__spacer" />
        <PButton variant="ghost" :disabled="busy" @click="confirmingDelete = false">Keep</PButton>
        <PButton variant="accent" :disabled="busy" @click="remove">Delete</PButton>
      </template>

      <template v-else>
        <PButton
          variant="ghost"
          :disabled="busy || finding.status === 'VALIDATED'"
          @click="patch({ status: 'VALIDATED' }, 'Finding validated')"
        >
          <template #icon><PIcon name="check" :size="12" /></template>
          Validate
        </PButton>

        <PButton variant="ghost" @click="retest">
          <template #icon><PIcon name="refresh" :size="12" /></template>
          Re-test
        </PButton>

        <PIconButton tooltip="Delete finding" @click="confirmingDelete = true">
          <PIcon name="close" :size="12" />
        </PIconButton>

        <span class="p-finding-inspector__spacer" />

        <PButton
          variant="primary"
          :disabled="busy || finding.status === 'REPORTED'"
          @click="patch({ status: 'REPORTED' }, 'Finding marked as reported')"
        >
          <template #icon><PIcon name="external" :size="12" /></template>
          Report
        </PButton>
      </template>
    </footer>
    </aside>
  </Transition>
</template>

<style scoped>
.p-finding-inspector {
  position: relative;
  transition: width 320ms var(--ease-out);
  flex-shrink: 0;
  background: var(--surface);
  border-radius: var(--r-3);
  box-shadow: var(--shadow-2);
  margin: 6px 0 0 6px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.p-finding-inspector.is-dragging {
  transition: none;
}

.p-finding-inspector-enter-active,
.p-finding-inspector-leave-active {
  transition:
    transform var(--dur-slow) var(--ease-out),
    opacity var(--dur-slow) var(--ease-out),
    margin var(--dur-slow) var(--ease-out);
}

.p-finding-inspector-enter-from,
.p-finding-inspector-leave-to {
  opacity: 0;
  transform: translateX(16px);
  margin-right: -32px;
}

.p-finding-inspector__head {
  padding: 14px 16px;
  border-bottom: 1px solid var(--line);
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.p-finding-inspector__head-body {
  flex: 1;
  min-width: 0;
}

.p-finding-inspector__title {
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 500;
  color: var(--fg);
  line-height: 1.3;
  margin-bottom: 6px;
}

.p-finding-inspector__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: var(--t-xs);
  color: var(--fg-subtle);
}

.p-finding-inspector__cwe,
.p-finding-inspector__cvss {
  font-family: var(--font-mono);
}

.p-finding-inspector__tabs {
  display: flex;
  border-bottom: 1px solid var(--line);
  padding: 0 16px;
  flex-shrink: 0;
}

.p-finding-inspector__tab {
  padding: 8px 10px;
  font-size: var(--t-sm);
  font-weight: 500;
  color: var(--fg-subtle);
  border-bottom: 1.5px solid transparent;
  margin-bottom: -1px;
  transition: color var(--dur-fast) var(--ease);
}

.p-finding-inspector__tab:hover {
  color: var(--fg);
}

.p-finding-inspector__tab.is-active {
  color: var(--fg);
  border-bottom-color: var(--fg);
}

.p-finding-inspector__body {
  flex: 1;
  overflow-y: auto;
  padding: 14px 16px;
  display: grid;
  gap: 18px;
}

.p-finding-inspector__stats {
  display: grid;
  grid-template-columns: 1fr 1fr;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.p-finding-inspector__block {
  display: grid;
  gap: 6px;
}

.p-finding-inspector__prose {
  font-size: 14px;
  line-height: 1.6;
  color: var(--fg);
  margin: 0;
}

.p-finding-inspector__param {
  display: inline-block;
  padding: 4px 8px;
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--accent);
  background: var(--accent-soft);
  border: 1px solid var(--line);
  border-radius: var(--r-1);
}

.p-finding-inspector__signature {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--r-2);
  color: var(--fg-muted);
}

.p-finding-inspector__sig-id {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
}

.p-finding-inspector__spacer {
  flex: 1;
}

.p-finding-inspector__view-template {
  font-size: var(--t-xs);
  color: var(--accent);
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.p-finding-inspector__evidence {
  display: grid;
  gap: 10px;
}

.p-finding-inspector__extract {
  font-family: var(--font-mono);
  font-size: 11px;
  padding: 8px 10px;
  background: var(--bg-sunken);
  border: 1px solid var(--line);
  border-radius: var(--r-2);
  color: var(--fg);
}

.p-finding-inspector__extract-key {
  color: var(--accent);
}

.p-finding-inspector__extract-val {
  color: var(--ok);
}

.p-finding-inspector__ref {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid var(--line-soft);
  font-size: var(--t-sm);
  color: var(--fg);
}

.p-finding-inspector__ref-label {
  flex: 1;
}

.p-finding-inspector__ref-url {
  font-family: var(--font-mono);
  font-size: var(--t-xs);
  color: var(--fg-subtle);
}

.p-finding-inspector__timeline {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-finding-inspector__t-row {
  display: flex;
  gap: 14px;
  padding: 12px 0;
  border-bottom: 1px solid var(--line-soft);
}

.p-finding-inspector__t-when {
  width: 60px;
  font-size: var(--t-xs);
  color: var(--fg-faint);
  font-family: var(--font-mono);
  flex-shrink: 0;
  padding-top: 2px;
}

.p-finding-inspector__t-dot {
  width: 4px;
  height: 4px;
  background: var(--fg-subtle);
  border-radius: 999px;
  margin-top: 7px;
  flex-shrink: 0;
}

.p-finding-inspector__t-body {
  flex: 1;
  min-width: 0;
}

.p-finding-inspector__t-text {
  font-size: var(--t-sm);
  color: var(--fg);
}

.p-finding-inspector__t-who {
  font-size: var(--t-xs);
  color: var(--fg-faint);
  margin-top: 2px;
  font-family: var(--font-mono);
}

.p-finding-inspector__foot {
  display: flex;
  gap: 6px;
  padding: 10px 16px;
  border-top: 1px solid var(--line);
  background: var(--bg);
}

.p-finding-inspector__triage {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.p-finding-inspector__muted {
  font-size: var(--t-sm);
  color: var(--fg-subtle);
  margin: 0;
}

.p-finding-inspector__match {
  display: grid;
  gap: 6px;
}

.p-finding-inspector__message {
  max-height: 260px;
  display: flex;
  flex-direction: column;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: hidden;
}

.p-finding-inspector__extract {
  word-break: break-all;
}

.p-finding-inspector__confirm {
  align-self: center;
  font-size: var(--t-sm);
  color: var(--fg);
}
</style>

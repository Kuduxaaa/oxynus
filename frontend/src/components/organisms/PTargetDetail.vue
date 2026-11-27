<script setup lang="ts">
/**
 * Target detail panel: header and tabs (overview, assets, findings, scans, notes).
 *
 * Owns the active tab and the inline editing of the target. Finding clicks
 * push the finding into the inspector; scan clicks open the scan console.
 */
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PPanelHeader from '../molecules/PPanelHeader.vue'
import type { PanelTab } from '../molecules/PPanelHeader.vue'
import PRiskMeter from '../atoms/PRiskMeter.vue'
import PIcon from '../atoms/PIcon.vue'
import PButton from '../atoms/PButton.vue'
import PStat from '../atoms/PStat.vue'
import PSection from '../atoms/PSection.vue'
import PSelect from '../atoms/PSelect.vue'
import PTextarea from '../atoms/PTextarea.vue'
import PFormField from '../atoms/PFormField.vue'
import PSeverityBadge from '../atoms/PSeverityBadge.vue'
import PStatusPill from '../atoms/PStatusPill.vue'
import PScanStatusPill from '../molecules/PScanStatusPill.vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import { useFindingsStore } from '@/stores/findings'
import { useScansStore } from '@/stores/scans'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { fmtRel } from '@/utils/time'
import type { Target, TargetStatus, TargetType } from '@/types'

interface Props {
  target: Target
}

const props = defineProps<Props>()

const findings = useFindingsStore()
const scans = useScansStore()
const targets = useTargetsStore()
const vaults = useVaultsStore()
const ui = useUiStore()
const router = useRouter()

type TabId = 'overview' | 'assets' | 'findings' | 'scans' | 'notes'

const tab = ref<TabId>('overview')

const targetFindings = computed(() => findings.byTarget(props.target.id))

const targetScans = computed(() =>
  scans.items
    .filter((s) => s.target_id === props.target.id)
    .sort((a, b) => b.created_at.getTime() - a.created_at.getTime()),
)

const tabs = computed<PanelTab[]>(() => [
  { id: 'overview', label: 'Overview' },
  { id: 'assets', label: 'Assets' },
  { id: 'findings', label: 'Findings', count: targetFindings.value.length },
  { id: 'scans', label: 'Scans', count: targetScans.value.length },
  { id: 'notes', label: 'Notes' },
])

const breadcrumb = computed(() => [
  { label: vaults.active?.name ?? 'Vault', onClick: () => void router.push('/') },
  { label: 'Targets' },
  { label: props.target.identifier },
])

const TYPE_OPTIONS = [
  { value: 'WEB', label: 'Web application' },
  { value: 'API', label: 'API endpoint' },
  { value: 'MOBILE', label: 'Mobile app' },
  { value: 'NETWORK', label: 'Network host' },
  { value: 'CLOUD', label: 'Cloud resource' },
  { value: 'OTHER', label: 'Other' },
]

const STATUS_OPTIONS = [
  { value: 'ACTIVE', label: 'Active' },
  { value: 'VULNERABLE', label: 'Vulnerable' },
  { value: 'ARCHIVED', label: 'Archived' },
  { value: 'BLACKLISTED', label: 'Blacklisted' },
]

/**
 * Browser URL for the target, or null for wildcards which cannot be opened.
 */
const openUrl = computed<string | null>(() => {
  if (props.target.is_wildcard || props.target.identifier.includes('*')) {
    return null
  }

  const identifier = props.target.identifier

  return /^https?:\/\//i.test(identifier) ? identifier : `https://${identifier}`
})

function openInBrowser(): void {
  if (openUrl.value) {
    window.open(openUrl.value, '_blank', 'noopener,noreferrer')
  }
}

function runScan(): void {
  ui.open('scan', { targetId: props.target.id })
}

/**
 * Re-open the scan dialog with the engines of this target's latest scan.
 */
function rescan(): void {
  const latest = targetScans.value[0]

  ui.open('scan', { targetId: props.target.id, engines: latest ? [...latest.engines] : [] })
}

function openScan(id: number): void {
  scans.open(id).catch(ui.fail)
  void router.push('/scans')
}

function formatDuration(seconds: number | null): string {
  if (seconds === null) {
    return '—'
  }

  if (seconds < 60) {
    return `${seconds.toFixed(1)}s`
  }

  const minutes = Math.floor(seconds / 60)

  return `${minutes}m ${Math.round(seconds % 60)}s`
}

const saving = ref<boolean>(false)
const descriptionDraft = ref<string>('')
const confirmingDelete = ref<boolean>(false)
const deleting = ref<boolean>(false)

const descriptionDirty = computed<boolean>(
  () => descriptionDraft.value.trim() !== (props.target.description ?? '').trim(),
)

/**
 * Sync the description draft when another target is shown, or when the
 * saved description changes while the draft had no unsaved edits.
 */
watch(
  () => [props.target.id, props.target.description] as const,
  ([id, description], previous) => {
    const switched = !previous || previous[0] !== id
    const untouched = descriptionDraft.value.trim() === (previous?.[1] ?? '').trim()

    if (switched || untouched) {
      descriptionDraft.value = description ?? ''
    }

    if (switched) {
      confirmingDelete.value = false
    }
  },
  { immediate: true },
)

/**
 * Send a partial update for this target and report failures as a toast.
 */
async function patch(input: { status?: TargetStatus; target_type?: TargetType; description?: string | null }): Promise<void> {
  saving.value = true

  try {
    await targets.update(props.target.id, input)
  } catch (error) {
    ui.fail(error)
  } finally {
    saving.value = false
  }
}

async function saveDescription(): Promise<void> {
  const value = descriptionDraft.value.trim()

  await patch({ description: value || null })
}

function revertDescription(): void {
  descriptionDraft.value = props.target.description ?? ''
}

/**
 * Delete this target once the inline confirmation is accepted.
 */
async function deleteTarget(): Promise<void> {
  const identifier = props.target.identifier
  deleting.value = true

  try {
    await targets.remove(props.target.id)
    ui.notify(`Target ${identifier} deleted`)
  } catch (error) {
    ui.fail(error)
  } finally {
    deleting.value = false
    confirmingDelete.value = false
  }
}
</script>

<template>
  <PPanelHeader
    :breadcrumb="breadcrumb"
    :title="target.identifier"
    :tabs="tabs"
    :active-tab="tab"
    @tab="(id: string) => (tab = id as TabId)"
  >
    <template #subtitle>
      <span class="p-target-detail__subtitle">
        <span>{{ target.target_type.toLowerCase() }}</span>
        <template v-if="target.ip_address">
          <span class="p-target-detail__sep">·</span>
          <span class="p-target-detail__ip">{{ target.ip_address }}</span>
        </template>
        <span class="p-target-detail__sep">·</span>
        <PRiskMeter :score="target.risk_score" :width="60" />
      </span>
    </template>
    <template #actions>
      <PButton v-if="targetScans.length" variant="ghost" @click="rescan">
        <template #icon><PIcon name="refresh" :size="12" /></template>Re-scan
      </PButton>
      <PButton v-if="openUrl" variant="ghost" @click="openInBrowser">
        <template #icon><PIcon name="external" :size="12" /></template>Open
      </PButton>
      <PButton variant="primary" @click="runScan">
        <template #icon><PIcon name="scan" :size="12" /></template>Run scan
      </PButton>
    </template>
  </PPanelHeader>

  <div class="p-target-detail__body">
    <template v-if="tab === 'overview'">
      <div class="p-target-detail__overview">
        <div class="p-target-detail__stats">
          <PStat
            label="Status"
            :value="target.status.toLowerCase()"
            :mono="false"
            :value-color="target.status === 'VULNERABLE' ? 'var(--sev-high)' : 'var(--fg)'"
          />
          <PStat
            label="Last scanned"
            :value="target.last_scanned_at ? fmtRel(target.last_scanned_at) : 'never'"
            :mono="false"
            divider
          />
          <PStat
            label="Findings"
            :value="target.findings_count"
            :value-color="target.findings_count > 0 ? 'var(--sev-high)' : 'var(--fg)'"
            divider
          />
          <PStat label="Risk" :value="target.risk_score" divider />
        </div>

        <PSection title="Details">
          <template #action>
            <span v-if="confirmingDelete" class="p-target-detail__inline-actions">
              <PButton variant="ghost" :disabled="deleting" @click="confirmingDelete = false">Cancel</PButton>
              <PButton variant="accent" :disabled="deleting" @click="deleteTarget">Delete target and its findings</PButton>
            </span>
            <PButton v-else variant="ghost" @click="confirmingDelete = true">Delete</PButton>
          </template>

          <div class="p-target-detail__details">
            <PFormField label="Type">
              <PSelect
                :model-value="target.target_type"
                :options="TYPE_OPTIONS"
                :disabled="saving"
                size="sm"
                @update:model-value="(v: string) => patch({ target_type: v as TargetType })"
              />
            </PFormField>

            <PFormField label="Status">
              <PSelect
                :model-value="target.status"
                :options="STATUS_OPTIONS"
                :disabled="saving"
                size="sm"
                @update:model-value="(v: string) => patch({ status: v as TargetStatus })"
              />
            </PFormField>

            <PFormField
              label="Description"
              class="p-target-detail__details-wide"
              :hint="target.created_at ? `Added ${fmtRel(target.created_at)}` : undefined"
            >
              <template v-if="descriptionDirty" #action>
                <span class="p-target-detail__inline-actions">
                  <PButton variant="ghost" :disabled="saving" @click="revertDescription">Revert</PButton>
                  <PButton variant="accent" :disabled="saving" @click="saveDescription">Save</PButton>
                </span>
              </template>
              <PTextarea
                v-model="descriptionDraft"
                :rows="2"
                placeholder="Notes about scope or testing constraints"
              />
            </PFormField>
          </div>
        </PSection>

        <PSection v-if="target.tech_stack.length" title="Detected technology">
          <div class="p-target-detail__tech">
            <span v-for="t in target.tech_stack" :key="t" class="p-target-detail__tech-pill">
              {{ t }}
            </span>
          </div>
        </PSection>

        <PSection title="Findings">
          <PEmptyTorii
            v-if="!targetFindings.length"
            title="No findings yet"
            hint="Run a scan against this target to surface vulnerabilities."
          />
          <table v-else class="p-target-detail__find-table">
            <thead>
              <tr>
                <th>Severity</th>
                <th>Title</th>
                <th>Status</th>
                <th>Signature</th>
                <th class="p-target-detail__col-right">Created</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="f in targetFindings"
                :key="f.id"
                class="p-target-detail__find-row"
                @click="findings.inspect(f.id)"
              >
                <td><PSeverityBadge :level="f.severity" /></td>
                <td>{{ f.title }}</td>
                <td><PStatusPill :status="f.status" /></td>
                <td class="p-target-detail__mono">{{ f.signature_id ?? '—' }}</td>
                <td class="p-target-detail__col-right p-target-detail__age">{{ fmtRel(f.created_at) }}</td>
              </tr>
            </tbody>
          </table>
        </PSection>
      </div>
    </template>

    <template v-if="tab === 'assets'">
      <PEmptyTorii
        title="No asset inventory yet"
        hint="Asset inventory is not built yet; it is on the roadmap."
      />
    </template>

    <template v-if="tab === 'findings'">
      <PEmptyTorii
        v-if="!targetFindings.length"
        title="No findings yet"
        hint="Run a scan against this target to surface vulnerabilities."
      />
      <table v-else class="p-target-detail__find-table p-target-detail__find-table--full">
        <thead>
          <tr>
            <th>Severity</th>
            <th>Title</th>
            <th>Status</th>
            <th>Signature</th>
            <th class="p-target-detail__col-right">Created</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="f in targetFindings"
            :key="f.id"
            class="p-target-detail__find-row"
            @click="findings.inspect(f.id)"
          >
            <td><PSeverityBadge :level="f.severity" /></td>
            <td>{{ f.title }}</td>
            <td><PStatusPill :status="f.status" /></td>
            <td class="p-target-detail__mono">{{ f.signature_id ?? '—' }}</td>
            <td class="p-target-detail__col-right p-target-detail__age">{{ fmtRel(f.created_at) }}</td>
          </tr>
        </tbody>
      </table>
    </template>

    <template v-if="tab === 'scans'">
      <PEmptyTorii
        v-if="!targetScans.length"
        title="No scans yet"
        hint="Scans run against this target will be listed here."
      >
        <template #action>
          <PButton variant="accent" @click="runScan">
            <template #icon><PIcon name="scan" :size="12" /></template>Run scan
          </PButton>
        </template>
      </PEmptyTorii>
      <table v-else class="p-target-detail__scans">
        <thead>
          <tr>
            <th>#</th>
            <th>Engines</th>
            <th>Status</th>
            <th>Duration</th>
            <th class="p-target-detail__col-right">Findings</th>
            <th>Started</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="s in targetScans"
            :key="s.id"
            class="p-target-detail__find-row"
            :title="s.error_message ?? undefined"
            @click="openScan(s.id)"
          >
            <td class="p-target-detail__s-id">#{{ s.id }}</td>
            <td class="p-target-detail__s-type">{{ s.engines.length ? s.engines.join(', ') : '—' }}</td>
            <td><PScanStatusPill :status="s.status" /></td>
            <td class="p-target-detail__s-dur">{{ formatDuration(s.duration_seconds) }}</td>
            <td
              class="p-target-detail__col-right p-target-detail__s-finds"
              :class="{ 'has-findings': s.findings_count > 0 }"
            >{{ s.findings_count }}</td>
            <td class="p-target-detail__s-started">{{ s.started_at ? fmtRel(s.started_at) : 'not started' }}</td>
          </tr>
        </tbody>
      </table>
    </template>

    <template v-if="tab === 'notes'">
      <PEmptyTorii
        title="No notes yet"
        hint="Target notes are not built yet; they are on the roadmap."
      />
    </template>
  </div>
</template>

<style scoped>
.p-target-detail__subtitle {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.p-target-detail__sep {
  color: var(--fg-faint);
}

.p-target-detail__ip {
  font-family: var(--font-mono);
}

.p-target-detail__body {
  flex: 1;
  overflow-y: auto;
  padding: var(--s-8) var(--s-10);
}

.p-target-detail__overview {
  display: grid;
  gap: var(--s-9);
  max-width: 1100px;
}

.p-target-detail__stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.p-target-detail__details {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px var(--s-9);
}

.p-target-detail__details-wide {
  grid-column: 1 / -1;
}

.p-target-detail__inline-actions {
  display: inline-flex;
  gap: 4px;
}

.p-target-detail__tech {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.p-target-detail__tech-pill {
  font-size: var(--t-sm);
  padding: 3px 8px;
  font-family: var(--font-mono);
  color: var(--fg-muted);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--r-1);
}

.p-target-detail__find-table,
.p-target-detail__scans {
  width: 100%;
  border-collapse: collapse;
  border-top: 1px solid var(--line);
  font-size: var(--t-sm);
}

.p-target-detail__find-table--full {
  border-top: 0;
}

.p-target-detail__find-table th,
.p-target-detail__scans th {
  font-size: var(--t-xs);
  text-transform: uppercase;
  letter-spacing: var(--tracking-label);
  color: var(--fg-subtle);
  font-weight: 500;
  text-align: left;
  padding: 8px 10px;
  border-bottom: 1px solid var(--line);
}

.p-target-detail__find-table td,
.p-target-detail__scans td {
  padding: 8px 10px;
  border-bottom: 1px solid var(--line-soft);
  color: var(--fg);
  vertical-align: middle;
}

.p-target-detail__find-row {
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease);
}

.p-target-detail__find-row:hover td {
  background: var(--hover);
}

.p-target-detail__col-right {
  text-align: right;
}

.p-target-detail__age {
  color: var(--fg-subtle);
  font-size: var(--t-xs);
}

.p-target-detail__mono {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 200px;
}

.p-target-detail__s-id {
  font-family: var(--font-mono);
  color: var(--fg-faint);
}

.p-target-detail__s-type {
  font-family: var(--font-mono);
  color: var(--fg);
  font-size: 12px;
}

.p-target-detail__s-dur,
.p-target-detail__s-finds {
  color: var(--fg-muted);
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

.p-target-detail__s-finds.has-findings {
  color: var(--sev-high);
}

.p-target-detail__s-started {
  color: var(--fg-subtle);
}
</style>

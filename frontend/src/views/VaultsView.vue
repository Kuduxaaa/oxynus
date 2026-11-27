<script setup lang="ts">
/**
 * Vaults view: bug bounty program list and the active vault overview.
 *
 * Every number on this page comes from the vault statistics returned by the
 * API; the activity feed is built from the active vault's scans and findings.
 */
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PPanelHeader from '@/components/molecules/PPanelHeader.vue'
import PPlatformGlyph from '@/components/molecules/PPlatformGlyph.vue'
import PEditableList from '@/components/molecules/PEditableList.vue'
import PRunningPulse from '@/components/atoms/PRunningPulse.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PButton from '@/components/atoms/PButton.vue'
import PStat from '@/components/atoms/PStat.vue'
import PSection from '@/components/atoms/PSection.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import { useFindingsStore } from '@/stores/findings'
import { useScansStore } from '@/stores/scans'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { fmtRel } from '@/utils/time'
import type { Severity, Vault } from '@/types'

const ACTIVITY_LIMIT = 8

const vaults = useVaultsStore()
const scans = useScansStore()
const findings = useFindingsStore()
const ui = useUiStore()
const router = useRouter()

const totalFindings = computed<number>(() =>
  vaults.items.reduce((sum, v) => sum + v.stats.findings, 0),
)

type ActivityKind = 'scan' | 'scan-failed' | 'finding'

interface ActivityEvent {
  key: string
  at: Date
  kind: ActivityKind
  text: string
  open: () => void
}

const ACTIVITY_COLORS: Record<ActivityKind, string> = {
  scan: 'var(--sev-info)',
  'scan-failed': 'var(--err)',
  finding: 'var(--sev-high)',
}

/**
 * Latest scans and findings of the active vault, newest first.
 */
const activityEvents = computed<ActivityEvent[]>(() => {
  const scanEvents = scans.items.map<ActivityEvent>((scan) => {
    const engines = scan.engines.length ? scan.engines.join(', ') : 'scan'
    const found = scan.status === 'COMPLETED' ? ` · ${scan.findings_count} findings` : ''

    return {
      key: `scan-${scan.id}`,
      at: scan.completed_at ?? scan.started_at ?? scan.created_at,
      kind: scan.status === 'FAILED' ? 'scan-failed' : 'scan',
      text: `${engines} ${scan.status.toLowerCase()} on ${scan.target_identifier}${found}`,
      open: () => openScan(scan.id),
    }
  })

  const findingEvents = findings.items.map<ActivityEvent>((finding) => {
    const where = finding.target_identifier ? ` · ${finding.target_identifier}` : ''

    return {
      key: `finding-${finding.id}`,
      at: finding.created_at,
      kind: 'finding',
      text: `${finding.title} — ${finding.severity.toLowerCase()}${where}`,
      open: () => openFinding(finding.id),
    }
  })

  return [...scanEvents, ...findingEvents]
    .sort((a, b) => b.at.getTime() - a.at.getTime())
    .slice(0, ACTIVITY_LIMIT)
})

/**
 * Compact age for the activity column ("now", "8m", "3h", "2d", "5w", "1y").
 */
function shortAge(date: Date): string {
  const minutes = Math.round((Date.now() - date.getTime()) / 60_000)

  if (minutes < 1) {
    return 'now'
  }

  if (minutes < 60) {
    return `${minutes}m`
  }

  const hours = Math.round(minutes / 60)

  if (hours < 24) {
    return `${hours}h`
  }

  const days = Math.round(hours / 24)

  if (days < 7) {
    return `${days}d`
  }

  const weeks = Math.round(days / 7)

  return weeks < 52 ? `${weeks}w` : `${Math.round(weeks / 52)}y`
}

function openScan(id: number): void {
  scans.open(id).catch(ui.fail)
  void router.push('/scans')
}

function openFinding(id: number): void {
  findings.inspect(id)
  void router.push('/findings')
}

interface SeverityBar {
  sev: Lowercase<Severity>
  count: number
}

function severityBars(vault: Vault): SeverityBar[] {
  return [
    { sev: 'critical', count: vault.stats.critical },
    { sev: 'high', count: vault.stats.high },
    { sev: 'medium', count: vault.stats.medium },
    { sev: 'low', count: vault.stats.low },
    { sev: 'info', count: vault.stats.info },
  ]
}

function maxBar(bars: SeverityBar[]): number {
  return Math.max(...bars.map((b) => b.count), 1)
}

const editingScope = ref<boolean>(false)
const savingScope = ref<boolean>(false)
const scopeIn = ref<string[]>([])
const scopeOut = ref<string[]>([])

const confirmingDelete = ref<boolean>(false)
const deleting = ref<boolean>(false)

watch(
  () => vaults.activeId,
  () => {
    editingScope.value = false
    confirmingDelete.value = false
  },
)

function editScope(): void {
  if (!vaults.active) {
    return
  }

  scopeIn.value = [...vaults.active.scope_rules.in]
  scopeOut.value = [...vaults.active.scope_rules.out]
  editingScope.value = true
}

/**
 * Persist the edited scope rules on the active vault.
 */
async function saveScope(): Promise<void> {
  if (!vaults.active) {
    return
  }

  savingScope.value = true

  try {
    await vaults.update(vaults.active.id, { scope_rules: { in: scopeIn.value, out: scopeOut.value } })
    editingScope.value = false
    ui.notify('Scope saved')
  } catch (error) {
    ui.fail(error)
  } finally {
    savingScope.value = false
  }
}

/**
 * Delete the active vault once the inline confirmation is accepted.
 */
async function deleteVault(): Promise<void> {
  if (!vaults.active) {
    return
  }

  const name = vaults.active.name
  deleting.value = true

  try {
    await vaults.remove(vaults.active.id)
    ui.notify(`Vault ${name} deleted`)
  } catch (error) {
    ui.fail(error)
  } finally {
    deleting.value = false
    confirmingDelete.value = false
  }
}
</script>

<template>
  <PSecondaryNav
    title="Vaults"
    :footer="`${vaults.items.length} programs · ${totalFindings} findings`"
  >
    <template #action>
      <PIconButton tooltip="New vault" shortcut="N" @click="ui.open('vault')">
        <PIcon name="plus" :size="14" />
      </PIconButton>
    </template>

    <PNavRow
      v-for="v in vaults.items"
      :key="v.id"
      :active="v.id === vaults.activeId"
      :label="v.name"
      :sub="v.target_domain"
      @click="vaults.setActive(v.id)"
    >
      <template #leading>
        <PPlatformGlyph :platform="v.platform" />
      </template>
      <template v-if="v.stats.scans_running > 0" #trailing>
        <PRunningPulse />
      </template>
    </PNavRow>
  </PSecondaryNav>

  <PMainPanel>
    <template v-if="vaults.active">
      <PPanelHeader
        :breadcrumb="[{ label: 'Vaults' }, { label: vaults.active.name }]"
        :title="vaults.active.name"
      >
        <template #subtitle>
          <span class="p-vaults__subtitle">
            <span>{{ vaults.active.target_domain }}</span>
            <span class="p-vaults__sep">·</span>
            <span class="p-vaults__platform">{{ vaults.active.platform.toLowerCase() }}</span>
            <template v-if="vaults.active.program_url">
              <span class="p-vaults__sep">·</span>
              <a
                :href="vaults.active.program_url"
                target="_blank"
                rel="noopener noreferrer"
                class="p-vaults__link"
              >
                program page <PIcon name="external" :size="11" />
              </a>
            </template>
          </span>
        </template>
        <template #actions>
          <template v-if="confirmingDelete">
            <PButton variant="ghost" :disabled="deleting" @click="confirmingDelete = false">Cancel</PButton>
            <PButton variant="accent" :disabled="deleting" @click="deleteVault">
              Delete vault and all its data
            </PButton>
          </template>
          <template v-else>
            <PButton variant="ghost" @click="confirmingDelete = true">Delete</PButton>
            <PButton variant="secondary" @click="ui.open('scan')">
              <template #icon><PIcon name="scan" :size="12" /></template>
              Run scan
            </PButton>
            <PButton variant="primary" @click="ui.open('target')">
              <template #icon><PIcon name="plus" :size="12" /></template>
              Add target
            </PButton>
          </template>
        </template>
      </PPanelHeader>

      <div class="p-vaults__body">
        <div class="p-vaults__overview">
          <div class="p-vaults__stats">
            <PStat label="Targets" :value="vaults.active.stats.targets" />
            <PStat label="Findings" :value="vaults.active.stats.findings" divider />
            <PStat
              label="Critical"
              :value="vaults.active.stats.critical"
              value-color="var(--sev-critical)"
              divider
            />
            <PStat
              label="High"
              :value="vaults.active.stats.high"
              value-color="var(--sev-high)"
              divider
            />
            <PStat
              label="Last activity"
              :value="vaults.active.last_activity ? fmtRel(vaults.active.last_activity) : 'none yet'"
              :mono="false"
              divider
            />
          </div>

          <div class="p-vaults__columns">
            <PSection title="Scope">
              <template #action>
                <span v-if="editingScope" class="p-vaults__scope-actions">
                  <PButton variant="ghost" :disabled="savingScope" @click="editingScope = false">Cancel</PButton>
                  <PButton variant="accent" :disabled="savingScope" @click="saveScope">Save</PButton>
                </span>
                <PButton v-else variant="ghost" @click="editScope">Edit</PButton>
              </template>

              <div v-if="editingScope" class="p-vaults__scope">
                <div class="p-vaults__scope-block">
                  <div class="p-vaults__scope-head">
                    <span class="p-vaults__scope-dot" :style="{ background: 'var(--ok)' }" />
                    <span class="label">In scope</span>
                    <span class="p-vaults__scope-count">{{ scopeIn.length }}</span>
                  </div>
                  <PEditableList v-model="scopeIn" add-label="Rule" placeholder="*.example.com" />
                </div>
                <div class="p-vaults__scope-block">
                  <div class="p-vaults__scope-head">
                    <span class="p-vaults__scope-dot" :style="{ background: 'var(--err)' }" />
                    <span class="label">Out of scope</span>
                    <span class="p-vaults__scope-count">{{ scopeOut.length }}</span>
                  </div>
                  <PEditableList v-model="scopeOut" add-label="Rule" placeholder="admin.example.com" />
                </div>
              </div>

              <div v-else class="p-vaults__scope">
                <div class="p-vaults__scope-block">
                  <div class="p-vaults__scope-head">
                    <span class="p-vaults__scope-dot" :style="{ background: 'var(--ok)' }" />
                    <span class="label">In scope</span>
                    <span class="p-vaults__scope-count">{{ vaults.active.scope_rules.in.length }}</span>
                  </div>
                  <div
                    v-if="vaults.active.scope_rules.in.length === 0"
                    class="p-vaults__scope-empty"
                  >none</div>
                  <div
                    v-for="rule in vaults.active.scope_rules.in"
                    :key="rule"
                    class="p-vaults__scope-rule"
                  >{{ rule }}</div>
                </div>
                <div class="p-vaults__scope-block">
                  <div class="p-vaults__scope-head">
                    <span class="p-vaults__scope-dot" :style="{ background: 'var(--err)' }" />
                    <span class="label">Out of scope</span>
                    <span class="p-vaults__scope-count">{{ vaults.active.scope_rules.out.length }}</span>
                  </div>
                  <div
                    v-if="vaults.active.scope_rules.out.length === 0"
                    class="p-vaults__scope-empty"
                  >none</div>
                  <div
                    v-for="rule in vaults.active.scope_rules.out"
                    :key="rule"
                    class="p-vaults__scope-rule"
                  >{{ rule }}</div>
                </div>
              </div>
            </PSection>

            <PSection title="Recent activity">
              <div v-if="!activityEvents.length" class="p-vaults__activity-empty">
                No scans or findings yet
              </div>
              <ol v-else class="p-vaults__activity">
                <li
                  v-for="(e, i) in activityEvents"
                  :key="e.key"
                  class="p-vaults__activity-row"
                  :class="{ 'is-last': i === activityEvents.length - 1 }"
                  :title="e.at.toLocaleString()"
                  @click="e.open"
                >
                  <span class="tabular p-vaults__activity-ts">{{ shortAge(e.at) }}</span>
                  <span class="p-vaults__activity-dot" :style="{ background: ACTIVITY_COLORS[e.kind] }" />
                  <span class="p-vaults__activity-text">{{ e.text }}</span>
                </li>
              </ol>
            </PSection>
          </div>

          <PSection title="Findings by severity">
            <div class="p-vaults__bars">
              <div
                v-for="bar in severityBars(vaults.active)"
                :key="bar.sev"
                class="p-vaults__bar-row"
              >
                <PSeverityBadge :level="bar.sev" variant="dot" />
                <div class="p-vaults__bar-track">
                  <div
                    class="p-vaults__bar-fill"
                    :style="{
                      width: `${(bar.count / maxBar(severityBars(vaults.active))) * 100}%`,
                      background: `var(--sev-${bar.sev})`,
                    }"
                  />
                </div>
                <span class="tabular p-vaults__bar-count">{{ bar.count }}</span>
              </div>
            </div>
          </PSection>
        </div>
      </div>
    </template>

    <PEmptyTorii v-else-if="vaults.error" title="Cannot load vaults" :hint="vaults.error">
      <template #action>
        <PButton variant="secondary" @click="vaults.load()">
          <template #icon><PIcon name="refresh" :size="12" /></template>
          Retry
        </PButton>
      </template>
    </PEmptyTorii>

    <PEmptyTorii
      v-else-if="vaults.loaded && !vaults.items.length"
      title="No vaults yet"
      hint="A vault holds one bug bounty program: its scope, targets, scans, and findings."
    >
      <template #action>
        <PButton variant="accent" @click="ui.open('vault')">
          <template #icon><PIcon name="plus" :size="12" /></template>
          New vault
        </PButton>
      </template>
    </PEmptyTorii>

    <PEmptyTorii v-else-if="vaults.loaded" title="No vault selected" hint="Choose a program from the list to begin." />
  </PMainPanel>
</template>

<style scoped>
.p-vaults__subtitle {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.p-vaults__sep {
  color: var(--fg-faint);
}

.p-vaults__platform {
  font-size: var(--t-xs);
  color: var(--fg-subtle);
  letter-spacing: 0.02em;
}

.p-vaults__link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--fg-muted);
}

.p-vaults__body {
  overflow-y: auto;
  flex: 1;
  padding: var(--s-8) var(--s-10);
}

.p-vaults__overview {
  display: grid;
  gap: var(--s-9);
  max-width: 1100px;
}

.p-vaults__stats {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.p-vaults__columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--s-9);
}

.p-vaults__scope {
  display: grid;
  gap: 14px;
}

.p-vaults__scope-actions {
  display: inline-flex;
  gap: 4px;
}

.p-vaults__scope-head {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.p-vaults__scope-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
}

.p-vaults__scope-count {
  font-size: var(--t-xs);
  color: var(--fg-subtle);
}

.p-vaults__scope-empty {
  font-size: var(--t-sm);
  color: var(--fg-faint);
  font-style: italic;
  padding-left: 14px;
}

.p-vaults__scope-rule {
  font-family: var(--font-mono);
  font-size: 12px;
  padding: 4px 8px 4px 14px;
  color: var(--fg);
  border-left: 1px solid var(--line);
}

.p-vaults__activity {
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-vaults__activity-empty {
  font-size: var(--t-sm);
  color: var(--fg-faint);
  font-style: italic;
}

.p-vaults__activity-row {
  display: flex;
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid var(--line-soft);
  cursor: pointer;
}

.p-vaults__activity-row.is-last {
  border-bottom: none;
}

.p-vaults__activity-row:hover .p-vaults__activity-text {
  color: var(--fg);
}

.p-vaults__activity-ts {
  width: 32px;
  font-size: var(--t-xs);
  color: var(--fg-faint);
  font-family: var(--font-mono);
  flex-shrink: 0;
  padding-top: 2px;
}

.p-vaults__activity-dot {
  width: 4px;
  height: 4px;
  border-radius: 999px;
  margin-top: 7px;
  flex-shrink: 0;
}

.p-vaults__activity-text {
  font-size: var(--t-sm);
  color: var(--fg-muted);
  line-height: 1.55;
  transition: color var(--dur-fast) var(--ease);
}

.p-vaults__bars {
  display: grid;
  gap: 6px;
}

.p-vaults__bar-row {
  display: grid;
  grid-template-columns: 70px 1fr 30px;
  align-items: center;
  gap: 10px;
}

.p-vaults__bar-track {
  height: 4px;
  background: var(--line-soft);
  border-radius: 999px;
  overflow: hidden;
}

.p-vaults__bar-fill {
  height: 100%;
  transition: width 600ms var(--ease-out);
}

.p-vaults__bar-count {
  font-size: var(--t-sm);
  color: var(--fg-muted);
  font-family: var(--font-mono);
  text-align: right;
}
</style>

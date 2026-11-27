<script setup lang="ts">
/**
 * Scans view — scan history sidebar + live streaming terminal output.
 *
 * History, status, log lines and stage progress come from the scans store,
 * which merges the API backfill with realtime events. The terminal sticks to
 * the bottom only while the reader is already at the bottom.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PPanelHeader from '@/components/molecules/PPanelHeader.vue'
import PScanLine from '@/components/molecules/PScanLine.vue'
import PScanStatusPill from '@/components/molecules/PScanStatusPill.vue'
import PRunningPulse from '@/components/atoms/PRunningPulse.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PButton from '@/components/atoms/PButton.vue'
import PFilterChip from '@/components/atoms/PFilterChip.vue'
import type { IconName } from '@/components/icons/icon-paths'
import { useScansStore } from '@/stores/scans'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import { fmtRel } from '@/utils/time'
import type { ScanLogLine } from '@/api/types'
import type { ScanRecord, ScanStatus } from '@/types'

type StreamFilter = 'all' | 'findings' | 'info' | 'warn' | 'error'

type MatchSeverity = 'critical' | 'high' | 'medium' | 'low'

const FILTERS: StreamFilter[] = ['all', 'findings', 'info', 'warn', 'error']
const MATCH_SEVERITIES: MatchSeverity[] = ['critical', 'high', 'medium', 'low']
const LIVE: ScanStatus[] = ['QUEUED', 'RUNNING']
const SEVERITY_PREFIX = /^\[(critical|high|medium|low|info)\]/i

const STATUS_ICON: Partial<Record<ScanStatus, IconName>> = {
  COMPLETED: 'check',
  FAILED: 'close',
  CANCELLED: 'stop',
  PAUSED: 'pause',
}

const scans = useScansStore()
const targets = useTargetsStore()
const ui = useUiStore()
const router = useRouter()

const filter = ref<StreamFilter>('all')
const containerRef = ref<HTMLDivElement | null>(null)
const stuck = ref<boolean>(true)
const confirmingDelete = ref<boolean>(false)
const busy = ref<boolean>(false)
const now = ref<number>(Date.now())

let ticker: number | undefined

const scan = computed<ScanRecord | undefined>(() => scans.active)
const isLive = computed<boolean>(() => !!scan.value && LIVE.includes(scan.value.status))
const isFinished = computed<boolean>(() => !!scan.value && !isLive.value && scan.value.status !== 'PAUSED')

const lines = computed<ScanLogLine[]>(() => (scan.value ? (scans.logs[scan.value.id] ?? []) : []))

const filtered = computed<ScanLogLine[]>(() => {
  if (filter.value === 'all') {
    return lines.value
  }

  if (filter.value === 'findings') {
    return lines.value.filter((l) => l.level === 'finding')
  }

  return lines.value.filter((l) => l.level === filter.value)
})

/**
 * Findings per severity, read from the `[severity]` prefix of finding lines.
 */
const counts = computed<Record<MatchSeverity, number>>(() => {
  const acc: Record<MatchSeverity, number> = { critical: 0, high: 0, medium: 0, low: 0 }

  for (const line of lines.value) {
    if (line.level !== 'finding') {
      continue
    }

    const severity = SEVERITY_PREFIX.exec(line.text)?.[1]?.toLowerCase() as MatchSeverity | undefined

    if (severity && severity in acc) {
      acc[severity] += 1
    }
  }

  return acc
})

const stages = computed(() => Object.entries(scan.value ? (scans.progress[scan.value.id] ?? {}) : {}))

const progressText = computed<string>(() => {
  if (!stages.value.length) {
    return scan.value?.status === 'QUEUED' ? 'waiting for a worker' : 'no progress reported'
  }

  return stages.value.map(([stage, p]) => `${stage} ${p.done}/${p.total}`).join(' · ')
})

const progressPercent = computed<number>(() => {
  if (isFinished.value) {
    return 100
  }

  const done = stages.value.reduce((sum, [, p]) => sum + p.done, 0)
  const total = stages.value.reduce((sum, [, p]) => sum + p.total, 0)

  return total > 0 ? Math.min(100, (done / total) * 100) : 0
})

const barColor = computed<string>(() => {
  if (scan.value?.status === 'FAILED') {
    return 'var(--err)'
  }

  if (scan.value?.status === 'CANCELLED') {
    return 'var(--fg-faint)'
  }

  return isFinished.value ? 'var(--ok)' : 'var(--accent)'
})

const timing = computed<string>(() => {
  const s = scan.value

  if (!s) {
    return ''
  }

  if (!s.started_at) {
    return `queued ${fmtRel(s.created_at)}`
  }

  const started = `started ${s.started_at.toLocaleTimeString('en-GB', { hour12: false })}`

  if (isLive.value) {
    return `${started} · ${formatDuration((now.value - s.started_at.getTime()) / 1000)} elapsed`
  }

  if (s.duration_seconds !== null) {
    return `${started} · ${s.status.toLowerCase()} in ${formatDuration(s.duration_seconds)}`
  }

  return started
})

/**
 * Engine summary lines shown once a scan has finished.
 */
const summary = computed<string[]>(() => {
  const data = scan.value?.summary ?? {}
  const parts: string[] = []
  const crawler = data.crawler as Record<string, number> | undefined
  const signature = data.signature as Record<string, number> | undefined

  if (crawler) {
    parts.push(`${crawler.pages_crawled ?? 0} pages crawled`)
    parts.push(`${crawler.endpoints ?? 0} injection points`)
    parts.push(`${crawler.parameters ?? 0} params · ${crawler.forms ?? 0} forms`)
  }

  if (signature) {
    parts.push(`${signature.signatures ?? 0} signatures run`)
    parts.push(`${signature.matched ?? 0} matched`)

    if (signature.errors) {
      parts.push(`${signature.errors} errors`)
    }
  }

  return parts
})

const blockedHosts = computed<string[]>(() => {
  const hosts = scan.value?.summary?.blocked_hosts

  return Array.isArray(hosts) ? (hosts as string[]) : []
})

const footer = computed<string>(() => `${scans.running.length} active · ${scans.items.length} total`)

function formatDuration(seconds: number): string {
  if (seconds < 60) {
    return `${seconds.toFixed(1)}s`
  }

  const m = Math.floor(seconds / 60)
  const s = Math.round(seconds % 60)

  return m < 60 ? `${m}m ${s}s` : `${Math.floor(m / 60)}h ${m % 60}m`
}

function historySub(item: ScanRecord): string {
  const status = item.status.toLowerCase()

  if (item.status === 'RUNNING') {
    const progress = Object.values(scans.progress[item.id] ?? {})
    const done = progress.reduce((sum, p) => sum + p.done, 0)
    const total = progress.reduce((sum, p) => sum + p.total, 0)

    return total ? `running ${done}/${total}` : 'running'
  }

  if (item.status === 'QUEUED') {
    return `queued · ${fmtRel(item.created_at)}`
  }

  const when = fmtRel(item.completed_at ?? item.created_at)
  const findings = item.findings_count ? ` · ${item.findings_count} found` : ''

  return `${status} · ${when}${findings}`
}

function select(id: number): void {
  if (id === scans.activeId && scans.logs[id]) {
    return
  }

  scans.open(id).catch((error: unknown) => ui.fail(error))
}

function onScroll(): void {
  const el = containerRef.value

  if (el) {
    stuck.value = el.scrollHeight - el.scrollTop - el.clientHeight < 24
  }
}

function scrollToBottom(): void {
  void nextTick(() => {
    if (containerRef.value) {
      containerRef.value.scrollTop = containerRef.value.scrollHeight
    }
  })
}

async function cancel(): Promise<void> {
  if (!scan.value || busy.value) {
    return
  }

  busy.value = true

  try {
    await scans.cancel(scan.value.id)
    ui.notify('Cancelling scan')
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
  }
}

async function remove(): Promise<void> {
  if (!scan.value || busy.value) {
    return
  }

  busy.value = true

  try {
    await scans.remove(scan.value.id)
    ui.notify('Scan deleted · its findings were kept')
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
    confirmingDelete.value = false
  }
}

function newScan(): void {
  if (!targets.items.length) {
    ui.open('target')
    return
  }

  ui.open('scan')
}

watch(
  () => filtered.value.length,
  () => {
    if (stuck.value) {
      scrollToBottom()
    }
  },
)

watch(
  () => scans.activeId,
  () => {
    confirmingDelete.value = false
    stuck.value = true
    scrollToBottom()
  },
)

watch(
  () => scans.items.length,
  () => {
    if (scans.activeId === null && scans.items[0]) {
      select(scans.items[0].id)
    }
  },
  { immediate: true },
)

onMounted(() => {
  ticker = window.setInterval(() => {
    if (isLive.value) {
      now.value = Date.now()
    }
  }, 1000)

  if (scans.activeId !== null && scans.logs[scans.activeId] === undefined) {
    select(scans.activeId)
  }
})

onBeforeUnmount(() => window.clearInterval(ticker))
</script>

<template>
  <PSecondaryNav title="Scan history" :footer="footer">
    <PNavRow
      v-for="item in scans.items"
      :key="item.id"
      :active="item.id === scans.activeId"
      :label="`${item.target_identifier || 'target'} · #${item.id}`"
      :sub="historySub(item)"
      @click="select(item.id)"
    >
      <template #leading>
        <PRunningPulse v-if="LIVE.includes(item.status)" :paused="item.status === 'QUEUED'" />
        <PIcon v-else :name="STATUS_ICON[item.status] ?? 'dot'" :size="12" />
      </template>
    </PNavRow>
  </PSecondaryNav>

  <PMainPanel>
    <template v-if="scan">
      <PPanelHeader
        :breadcrumb="[{ label: 'Scans' }, { label: `#${scan.id}` }]"
        :title="`${scan.engines.join(' + ') || 'scan'} · ${scan.target_identifier}`"
      >
        <template #subtitle>
          <span class="p-scans__subtitle">
            <PScanStatusPill :status="scan.status" />
            <span class="p-scans__sep">·</span>
            <span>{{ timing }}</span>
            <span class="p-scans__sep">·</span>
            <span class="p-scans__mono">{{ scan.url }}</span>
          </span>
        </template>

        <template #actions>
          <template v-if="confirmingDelete">
            <span class="p-scans__confirm">Delete scan? Findings are kept.</span>
            <PButton variant="ghost" :disabled="busy" @click="confirmingDelete = false">Keep</PButton>
            <PButton variant="accent" :disabled="busy" @click="remove">Delete</PButton>
          </template>

          <template v-else>
            <PButton v-if="isLive" variant="ghost" :disabled="busy" @click="cancel">
              <template #icon><PIcon name="stop" :size="12" /></template>
              Cancel
            </PButton>

            <PButton v-if="isFinished" variant="ghost" @click="confirmingDelete = true">
              <template #icon><PIcon name="close" :size="12" /></template>
              Delete
            </PButton>

            <PButton variant="ghost" @click="router.push('/findings')">
              <template #icon><PIcon name="external" :size="12" /></template>
              Findings
            </PButton>

            <PButton variant="secondary" @click="newScan">
              <template #icon><PIcon name="plus" :size="12" /></template>
              New scan
            </PButton>
          </template>
        </template>
      </PPanelHeader>

      <div class="p-scans__progress">
        <div class="p-scans__progress-row">
          <span class="label">Progress</span>
          <span class="tabular p-scans__progress-text">{{ progressText }}</span>
          <span class="p-scans__spacer" />

          <span
            v-for="sev in MATCH_SEVERITIES"
            :key="sev"
            class="p-scans__count"
            :style="{ color: counts[sev] > 0 ? `var(--sev-${sev})` : 'var(--fg-faint)' }"
          >
            <span
              class="p-scans__count-dot"
              :style="{ background: counts[sev] > 0 ? `var(--sev-${sev})` : 'var(--line-strong)' }"
            />
            {{ counts[sev] }} {{ sev }}
          </span>
        </div>

        <div class="p-scans__bar">
          <div
            class="p-scans__bar-fill"
            :style="{ width: `${progressPercent}%`, background: barColor }"
          />
        </div>

        <template v-if="isFinished">
          <div v-if="summary.length" class="p-scans__summary">
            <span v-for="part in summary" :key="part">{{ part }}</span>
          </div>

          <div v-if="blockedHosts.length" class="p-scans__note is-warn">
            Refused {{ blockedHosts.length }} out-of-scope host{{ blockedHosts.length === 1 ? '' : 's' }}:
            {{ blockedHosts.join(', ') }}
          </div>

          <div v-if="scan.error_message" class="p-scans__note is-error">{{ scan.error_message }}</div>
        </template>
      </div>

      <div class="p-scans__filter-bar">
        <span class="label p-scans__filter-label">View</span>

        <PFilterChip
          v-for="f in FILTERS"
          :key="f"
          variant="flat"
          :active="filter === f"
          @click="filter = f"
        >{{ f }}</PFilterChip>

        <span class="p-scans__spacer" />
        <span class="p-scans__filter-meta">{{ filtered.length }} lines</span>
      </div>

      <div ref="containerRef" class="p-scans__terminal" @scroll="onScroll">
        <PScanLine v-for="(line, i) in filtered" :key="`${line.ts}-${i}`" :line="line" />

        <div v-if="!filtered.length && !isLive" class="p-scans__terminal-empty">No log lines.</div>

        <div v-if="isLive && filter === 'all'" class="p-scans__cursor-row">
          <span></span>
          <span></span>
          <span class="p-scans__cursor" />
        </div>
      </div>
    </template>

    <PEmptyTorii
      v-else-if="!scans.loading && !scans.items.length"
      title="No scans yet"
      :hint="
        targets.items.length
          ? 'Crawl a target and run signatures against what it finds. Output streams here live.'
          : 'Scans run against targets. Add one to this vault to get started.'
      "
    >
      <template #action>
        <PButton v-if="targets.items.length" variant="accent" @click="ui.open('scan')">
          <template #icon><PIcon name="scan" :size="12" /></template>
          Start a scan
        </PButton>

        <PButton v-else variant="accent" @click="ui.open('target')">
          <template #icon><PIcon name="plus" :size="12" /></template>
          Add a target first
        </PButton>
      </template>
    </PEmptyTorii>

    <PEmptyTorii
      v-else-if="!scans.loading"
      title="Select a scan"
      hint="Pick a scan from the history to see its output."
    />
  </PMainPanel>
</template>

<style scoped>
.p-scans__subtitle {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.p-scans__sep {
  color: var(--fg-faint);
}

.p-scans__mono {
  font-family: var(--font-mono);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-scans__confirm {
  align-self: center;
  font-size: var(--t-sm);
  color: var(--fg);
  margin-right: 4px;
}

.p-scans__progress {
  border-bottom: 1px solid var(--line);
  padding: 12px 20px;
  background: var(--bg);
}

.p-scans__progress-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 10px;
}

.p-scans__progress-text {
  font-size: var(--t-sm);
  color: var(--fg);
  font-family: var(--font-mono);
}

.p-scans__spacer {
  flex: 1;
}

.p-scans__count {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: var(--t-xs);
  text-transform: uppercase;
  letter-spacing: var(--tracking-label);
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}

.p-scans__count-dot {
  width: 5px;
  height: 5px;
  border-radius: 999px;
}

.p-scans__bar {
  height: 2px;
  background: var(--line-soft);
  border-radius: 999px;
  overflow: hidden;
}

.p-scans__bar-fill {
  height: 100%;
  transition:
    width 200ms linear,
    background 200ms var(--ease);
}

.p-scans__summary {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 14px;
  margin-top: 10px;
  font-family: var(--font-mono);
  font-size: var(--t-xs);
  color: var(--fg-muted);
}

.p-scans__note {
  margin-top: 8px;
  font-family: var(--font-mono);
  font-size: var(--t-xs);
  line-height: 1.6;
  word-break: break-word;
}

.p-scans__note.is-warn {
  color: var(--warn);
}

.p-scans__note.is-error {
  color: var(--err);
}

.p-scans__filter-bar {
  display: flex;
  gap: 4px;
  padding: 8px 20px;
  border-bottom: 1px solid var(--line);
  align-items: center;
}

.p-scans__filter-label {
  margin-right: 8px;
}

.p-scans__filter-meta {
  font-family: var(--font-mono);
  font-size: var(--t-xs);
  color: var(--fg-faint);
}

.p-scans__terminal {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
  background: var(--bg-sunken);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.65;
}

.p-scans__terminal-empty {
  padding: 1px 20px;
  color: var(--fg-faint);
}

.p-scans__cursor-row {
  display: grid;
  grid-template-columns: 90px 60px 1fr;
  padding: 1px 20px;
}

.p-scans__cursor {
  width: 7px;
  height: 13px;
  background: var(--accent);
  display: inline-block;
  animation: phBlink 1s steps(2, end) infinite;
}
</style>

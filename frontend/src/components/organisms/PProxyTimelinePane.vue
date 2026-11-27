<script setup lang="ts">
/**
 * Proxy "Timeline" sub-pane: request histogram over the loaded history,
 * summary stats and top hosts, all computed from `proxy.items`.
 */

import { computed } from 'vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import { formatBytes } from '@/utils/format'
import { useProxyStore } from '@/stores/proxy'
import type { ProxyEntry } from '@/types'

const BUCKETS = 60

const AXIS_TICKS = 5

const proxy = useProxyStore()

interface Bucket {
  errors: number
  ok: number
}

function isError(entry: ProxyEntry): boolean {
  return entry.status >= 400 || Boolean(entry.error)
}

/**
 * Time range of the loaded history in epoch milliseconds.
 */
const range = computed(() => {
  if (!proxy.items.length) {
    return { start: 0, span: 0 }
  }

  let start = Infinity
  let end = -Infinity

  for (const entry of proxy.items) {
    start = Math.min(start, entry.ts)
    end = Math.max(end, entry.ts)
  }

  return { start, span: end - start }
})

const buckets = computed<Bucket[]>(() => {
  const result: Bucket[] = Array.from({ length: BUCKETS }, () => ({ errors: 0, ok: 0 }))
  const { start, span } = range.value

  for (const entry of proxy.items) {
    const index = span > 0 ? Math.min(BUCKETS - 1, Math.floor(((entry.ts - start) / span) * BUCKETS)) : BUCKETS - 1
    const bucket = result[index] as Bucket

    if (isError(entry)) {
      bucket.errors += 1
    } else {
      bucket.ok += 1
    }
  }

  return result
})

const maxBucket = computed<number>(() => Math.max(...buckets.value.map((b) => b.errors + b.ok), 1))

/**
 * Format an offset from the first request ("0s", "45s", "12m", "3h", "2d").
 */
function offset(ms: number): string {
  const seconds = Math.round(ms / 1000)

  if (seconds < 60) {
    return `${seconds}s`
  }

  if (seconds < 3600) {
    return `${Math.round(seconds / 60)}m`
  }

  if (seconds < 86400) {
    return `${Math.round(seconds / 3600)}h`
  }

  return `${Math.round(seconds / 86400)}d`
}

const axis = computed<string[]>(() =>
  Array.from({ length: AXIS_TICKS }, (_, i) => offset((range.value.span * i) / (AXIS_TICKS - 1))),
)

interface SummaryStat {
  label: string
  value: string
  hint: string
  color?: string
}

const stats = computed<SummaryStat[]>(() => {
  const total = proxy.items.length
  const timed = proxy.items.filter((t) => t.dur > 0)
  const avg = timed.length ? Math.round(timed.reduce((s, t) => s + t.dur, 0) / timed.length) : 0
  const errs = proxy.items.filter(isError).length
  const bytes = proxy.items.reduce((s, t) => s + t.size, 0)

  return [
    { label: 'Total', value: String(total), hint: 'requests loaded' },
    { label: 'Avg latency', value: timed.length ? `${avg}ms` : '—', hint: 'across all hosts' },
    { label: 'Errors', value: String(errs), hint: '4xx, 5xx and failed', color: 'var(--err)' },
    { label: 'Bytes', value: formatBytes(bytes), hint: 'received' },
  ]
})

interface HostStat {
  host: string
  count: number
  errors: number
  avgDur: number
}

const hosts = computed<HostStat[]>(() => {
  const acc: Record<string, { count: number; errors: number; durSum: number; timed: number }> = {}

  for (const t of proxy.items) {
    const cur = (acc[t.host] ??= { count: 0, errors: 0, durSum: 0, timed: 0 })

    cur.count++

    if (t.dur > 0) {
      cur.durSum += t.dur
      cur.timed++
    }

    if (isError(t)) {
      cur.errors++
    }
  }

  return Object.entries(acc)
    .map(([host, v]) => ({
      host,
      count: v.count,
      errors: v.errors,
      avgDur: v.timed ? Math.round(v.durSum / v.timed) : 0,
    }))
    .sort((a, b) => b.count - a.count)
})
</script>

<template>
  <div v-if="!proxy.items.length" class="p-proxy-timeline__empty">
    <PEmptyTorii title="No traffic to chart" hint="The timeline fills in as the proxy captures requests for this vault." />
  </div>

  <div v-else class="p-proxy-timeline">
    <section class="p-proxy-timeline__chart-section">
      <div class="label">Requests over time · {{ proxy.items.length }} loaded</div>
      <div class="p-proxy-timeline__chart">
        <div
          v-for="(b, i) in buckets"
          :key="i"
          class="p-proxy-timeline__bucket"
        >
          <div
            class="p-proxy-timeline__b-err"
            :style="{
              height: `${(b.errors / maxBucket) * 100}%`,
              minHeight: b.errors ? '1px' : '0',
            }"
          />
          <div
            class="p-proxy-timeline__b-ok"
            :style="{
              height: `${(b.ok / maxBucket) * 100}%`,
              minHeight: b.ok ? '1px' : '0',
            }"
          />
        </div>
      </div>
      <div class="p-proxy-timeline__axis">
        <span v-for="(tick, i) in axis" :key="i">{{ tick }}</span>
      </div>
    </section>

    <section class="p-proxy-timeline__stats">
      <div v-for="s in stats" :key="s.label" class="p-proxy-timeline__stat">
        <div class="label">{{ s.label }}</div>
        <div class="tabular p-proxy-timeline__stat-value" :style="{ color: s.color || 'var(--fg)' }">
          {{ s.value }}
        </div>
        <div class="p-proxy-timeline__stat-hint">{{ s.hint }}</div>
      </div>
    </section>

    <section>
      <div class="label p-proxy-timeline__hosts-label">Top hosts</div>
      <div class="p-proxy-timeline__hosts">
        <div v-for="h in hosts" :key="h.host" class="p-proxy-timeline__host-row">
          <span class="p-proxy-timeline__host-name">{{ h.host }}</span>
          <span class="tabular p-proxy-timeline__host-cell">{{ h.count }} reqs</span>
          <span
            class="tabular p-proxy-timeline__host-cell"
            :class="{ 'has-errors': h.errors > 0 }"
          >{{ h.errors }} err</span>
          <span class="tabular p-proxy-timeline__host-cell">{{ h.avgDur ? `${h.avgDur}ms avg` : '—' }}</span>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.p-proxy-timeline {
  flex: 1;
  overflow: auto;
  padding: 20px;
}

.p-proxy-timeline__chart-section {
  margin-bottom: 18px;
}

.p-proxy-timeline__chart {
  display: flex;
  align-items: flex-end;
  gap: 1px;
  height: 80px;
  border-bottom: 1px solid var(--line);
  margin-top: 8px;
}

.p-proxy-timeline__bucket {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
}

.p-proxy-timeline__b-err {
  background: var(--err);
}

.p-proxy-timeline__b-ok {
  background: var(--fg-muted);
  opacity: 0.6;
}

.p-proxy-timeline__axis {
  display: flex;
  justify-content: space-between;
  font-size: 10.5px;
  color: var(--fg-faint);
  font-family: var(--font-mono);
  margin-top: 6px;
}

.p-proxy-timeline__stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.p-proxy-timeline__stat {
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: var(--r-2);
  background: var(--surface);
}

.p-proxy-timeline__stat-value {
  font-size: 22px;
  font-weight: 500;
  letter-spacing: -0.02em;
  margin-top: 6px;
}

.p-proxy-timeline__stat-hint {
  font-size: 11px;
  color: var(--fg-subtle);
  margin-top: 2px;
}

.p-proxy-timeline__hosts-label {
  margin-bottom: 8px;
}

.p-proxy-timeline__hosts {
  border: 1px solid var(--line);
  border-radius: var(--r-2);
  background: var(--surface);
}

.p-proxy-timeline__host-row {
  display: grid;
  grid-template-columns: 1fr 80px 80px 80px;
  padding: 10px 14px;
  align-items: center;
  gap: 10px;
  border-top: 1px solid var(--line-soft);
}

.p-proxy-timeline__host-row:first-child {
  border-top: 0;
}

.p-proxy-timeline__host-name {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-proxy-timeline__host-cell {
  font-size: 11px;
  color: var(--fg-muted);
  text-align: right;
}

.p-proxy-timeline__host-cell.has-errors {
  color: var(--err);
}

.p-proxy-timeline__empty {
  flex: 1;
  display: flex;
  padding: 40px;
}
</style>

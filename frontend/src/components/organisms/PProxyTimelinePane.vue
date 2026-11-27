<script setup lang="ts">
/**
 * Timeline of the loaded HTTP history.
 *
 * Requests are bucketed over the visible time window and drawn as stacked
 * bars (successful, errors) with the average latency as a line. The wheel
 * zooms around the pointer, dragging selects a time range, and hovering a
 * bucket shows its numbers. Summary figures and the host table follow the
 * selected range, or the visible window when nothing is selected.
 */

import { useElementSize } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import PButton from '../atoms/PButton.vue'
import { useProxyStore } from '@/stores/proxy'
import type { ProxyEntry } from '@/types'
import { formatBytes } from '@/utils/format'

interface Bucket {
  start:   number
  end:     number
  ok:      number
  errors:  number
  latency: number
}

interface Range {
  start: number
  end:   number
}

const BUCKETS = 80
const HEIGHT = 220
const PAD_TOP = 14
const PAD_BOTTOM = 26
const MIN_SPAN = 2000

const proxy = useProxyStore()

const frame = ref<HTMLElement | null>(null)
const { width } = useElementSize(frame)

const view = ref<Range | null>(null)
const selection = ref<Range | null>(null)
const hover = ref<number | null>(null)
const brushFrom = ref<number | null>(null)

function isError(entry: ProxyEntry): boolean {
  return entry.status >= 400 || Boolean(entry.error)
}

const extent = computed<Range>(() => {
  let start = Infinity
  let end = -Infinity

  for (const entry of proxy.items) {
    start = Math.min(start, entry.ts)
    end = Math.max(end, entry.ts)
  }

  if (!Number.isFinite(start)) {
    return { start: 0, end: 1 }
  }

  return end - start < MIN_SPAN ? { start: start - MIN_SPAN / 2, end: end + MIN_SPAN / 2 } : { start, end }
})

const windowRange = computed<Range>(() => view.value ?? extent.value)

watch(
  () => proxy.items.length === 0,
  (empty) => {
    if (empty) {
      view.value = null
      selection.value = null
    }
  },
)

const buckets = computed<Bucket[]>(() => {
  const { start, end } = windowRange.value
  const step = (end - start) / BUCKETS
  const sums = Array.from({ length: BUCKETS }, () => ({ ok: 0, errors: 0, latency: 0, timed: 0 }))

  for (const entry of proxy.items) {
    if (entry.ts < start || entry.ts > end) {
      continue
    }

    const slot = sums[Math.min(BUCKETS - 1, Math.floor((entry.ts - start) / step))]!

    if (isError(entry)) slot.errors += 1
    else slot.ok += 1

    if (entry.dur > 0) {
      slot.latency += entry.dur
      slot.timed += 1
    }
  }

  return sums.map((slot, index) => ({
    start:   start + index * step,
    end:     start + (index + 1) * step,
    ok:      slot.ok,
    errors:  slot.errors,
    latency: slot.timed ? Math.round(slot.latency / slot.timed) : 0,
  }))
})

const peak = computed<number>(() => Math.max(1, ...buckets.value.map((bucket) => bucket.ok + bucket.errors)))
const peakLatency = computed<number>(() => Math.max(1, ...buckets.value.map((bucket) => bucket.latency)))

const plotHeight = HEIGHT - PAD_TOP - PAD_BOTTOM
const barWidth = computed<number>(() => Math.max(1, width.value / BUCKETS))

function x(time: number): number {
  const { start, end } = windowRange.value

  return ((time - start) / (end - start)) * width.value
}

function timeAt(px: number): number {
  const { start, end } = windowRange.value

  return start + (Math.min(Math.max(px, 0), width.value) / Math.max(width.value, 1)) * (end - start)
}

/**
 * Average latency per bucket as points on a square-root scale, so one
 * long-polling request does not flatten every other bucket to the floor.
 */
const latencyDots = computed<{ x: number; y: number; index: number }[]>(() =>
  buckets.value
    .map((bucket, index) => ({ bucket, index }))
    .filter(({ bucket }) => bucket.latency > 0)
    .map(({ bucket, index }) => ({
      index,
      x: (index + 0.5) * barWidth.value,
      y: PAD_TOP + plotHeight - Math.sqrt(bucket.latency / peakLatency.value) * plotHeight * 0.92,
    })),
)

function label(time: number, withSeconds = false): string {
  return new Date(time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: withSeconds ? '2-digit' : undefined })
}

const ticks = computed<{ px: number; text: string }[]>(() => {
  const { start, end } = windowRange.value
  const count = Math.max(2, Math.floor(width.value / 140))
  const seconds = end - start < 10 * 60_000

  return Array.from({ length: count + 1 }, (_, index) => {
    const time = start + ((end - start) * index) / count

    return { px: x(time), text: label(time, seconds) }
  })
})

const focus = computed<Range>(() => selection.value ?? windowRange.value)

const inFocus = computed<ProxyEntry[]>(() => proxy.items.filter((entry) => entry.ts >= focus.value.start && entry.ts <= focus.value.end))

const stats = computed(() => {
  const rows = inFocus.value
  const timed = rows.filter((entry) => entry.dur > 0).map((entry) => entry.dur).sort((a, b) => a - b)
  const p95 = timed.length ? timed[Math.min(timed.length - 1, Math.floor(timed.length * 0.95))] : 0

  return [
    { label: 'Requests', value: rows.length.toLocaleString() },
    { label: 'Errors', value: rows.filter(isError).length.toLocaleString(), tone: 'err' },
    { label: 'Median latency', value: timed.length ? `${timed[Math.floor(timed.length / 2)]} ms` : '—' },
    { label: 'p95 latency', value: timed.length ? `${p95} ms` : '—' },
    { label: 'Received', value: formatBytes(rows.reduce((sum, entry) => sum + entry.size, 0)) },
  ]
})

const hosts = computed(() => {
  const table = new Map<string, { count: number; errors: number; latency: number; timed: number }>()

  for (const entry of inFocus.value) {
    const row = table.get(entry.host) ?? { count: 0, errors: 0, latency: 0, timed: 0 }

    row.count += 1
    row.errors += isError(entry) ? 1 : 0

    if (entry.dur > 0) {
      row.latency += entry.dur
      row.timed += 1
    }

    table.set(entry.host, row)
  }

  const max = Math.max(1, ...[...table.values()].map((row) => row.count))

  return [...table.entries()]
    .map(([host, row]) => ({
      host,
      count:   row.count,
      errors:  row.errors,
      latency: row.timed ? Math.round(row.latency / row.timed) : 0,
      share:   row.count / max,
    }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 12)
})

const hovered = computed<Bucket | null>(() => (hover.value === null ? null : (buckets.value[hover.value] ?? null)))

function pointerX(event: PointerEvent | WheelEvent): number {
  const rect = frame.value?.getBoundingClientRect()

  return rect ? event.clientX - rect.left : 0
}

/**
 * Zoom around the pointer; the window never grows past the loaded history
 * nor shrinks below two seconds.
 */
function onWheel(event: WheelEvent): void {
  event.preventDefault()

  const { start, end } = windowRange.value
  const pivot = timeAt(pointerX(event))
  const factor = event.deltaY > 0 ? 1.25 : 0.8
  const span = Math.min(extent.value.end - extent.value.start, Math.max(MIN_SPAN, (end - start) * factor))
  const ratio = (pivot - start) / (end - start)

  let nextStart = pivot - span * ratio

  nextStart = Math.max(extent.value.start, Math.min(nextStart, extent.value.end - span))
  view.value = span >= extent.value.end - extent.value.start ? null : { start: nextStart, end: nextStart + span }
}

function onPointerDown(event: PointerEvent): void {
  if (event.button !== 0) {
    return
  }

  brushFrom.value = timeAt(pointerX(event))
  selection.value = null
  ;(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId)
}

function onPointerMove(event: PointerEvent): void {
  const px = pointerX(event)

  hover.value = Math.min(BUCKETS - 1, Math.max(0, Math.floor(px / barWidth.value)))

  if (brushFrom.value !== null) {
    const now = timeAt(px)

    selection.value = { start: Math.min(brushFrom.value, now), end: Math.max(brushFrom.value, now) }
  }
}

function onPointerUp(): void {
  if (brushFrom.value !== null && selection.value && selection.value.end - selection.value.start < (windowRange.value.end - windowRange.value.start) / 200) {
    selection.value = null
  }

  brushFrom.value = null
}

function zoomToSelection(): void {
  if (selection.value) {
    view.value = { ...selection.value }
    selection.value = null
  }
}

function resetView(): void {
  view.value = null
  selection.value = null
}
</script>

<template>
  <div v-if="!proxy.items.length" class="p-timeline__empty">
    <PEmptyTorii title="No traffic to chart" hint="The timeline fills in as the proxy captures requests for this vault." />
  </div>

  <div v-else class="p-timeline">
    <section class="p-timeline__card">
      <header class="p-timeline__head">
        <div>
          <div class="p-timeline__title">Requests over time</div>
          <div class="p-timeline__sub">
            {{ label(focus.start, true) }} – {{ label(focus.end, true) }}
            <template v-if="selection"> · selection</template>
            <template v-else-if="view"> · zoomed</template>
          </div>
        </div>

        <div class="p-timeline__legend">
          <span><i class="is-ok" />Success</span>
          <span><i class="is-err" />Errors</span>
          <span><i class="is-lat" />Avg latency</span>
        </div>

        <div class="p-timeline__actions">
          <PButton v-if="selection" size="sm" variant="secondary" @click="zoomToSelection">Zoom to selection</PButton>
          <PButton v-if="view || selection" size="sm" variant="ghost" @click="resetView">Reset</PButton>
        </div>
      </header>

      <div
        ref="frame"
        class="p-timeline__frame"
        @wheel="onWheel"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointerleave="hover = null"
      >
        <svg :width="width" :height="HEIGHT" role="img" aria-label="Requests over time">
          <line
            v-for="step in 4"
            :key="step"
            :x1="0"
            :x2="width"
            :y1="PAD_TOP + (plotHeight * (step - 1)) / 3"
            :y2="PAD_TOP + (plotHeight * (step - 1)) / 3"
            class="p-timeline__grid"
          />

          <g v-for="(bucket, index) in buckets" :key="index">
            <rect
              v-if="bucket.ok"
              :x="index * barWidth + 1"
              :width="Math.max(1, barWidth - 2)"
              :y="PAD_TOP + plotHeight - ((bucket.ok + bucket.errors) / peak) * plotHeight"
              :height="(bucket.ok / peak) * plotHeight"
              rx="2"
              class="p-timeline__bar"
              :class="{ 'is-hover': hover === index }"
            />
            <rect
              v-if="bucket.errors"
              :x="index * barWidth + 1"
              :width="Math.max(1, barWidth - 2)"
              :y="PAD_TOP + plotHeight - (bucket.errors / peak) * plotHeight"
              :height="(bucket.errors / peak) * plotHeight"
              rx="2"
              class="p-timeline__bar is-err"
            />
          </g>

          <circle
            v-for="dot in latencyDots"
            :key="`lat-${dot.index}`"
            :cx="dot.x"
            :cy="dot.y"
            :r="hover === dot.index ? 4 : 2.5"
            class="p-timeline__latency"
          />

          <rect
            v-if="selection"
            :x="x(selection.start)"
            :y="PAD_TOP - 6"
            :width="Math.max(1, x(selection.end) - x(selection.start))"
            :height="plotHeight + 6"
            rx="4"
            class="p-timeline__brush"
          />

          <line
            v-if="hover !== null"
            :x1="(hover + 0.5) * barWidth"
            :x2="(hover + 0.5) * barWidth"
            :y1="PAD_TOP"
            :y2="PAD_TOP + plotHeight"
            class="p-timeline__cursor"
          />

          <text
            v-for="tick in ticks"
            :key="tick.px"
            :x="Math.min(Math.max(tick.px, 24), width - 24)"
            :y="HEIGHT - 6"
            text-anchor="middle"
            class="p-timeline__tick"
          >{{ tick.text }}</text>
        </svg>

        <div
          v-if="hovered && hover !== null"
          class="p-timeline__tip"
          :style="{ left: `${Math.min(Math.max((hover + 0.5) * barWidth, 90), width - 90)}px` }"
        >
          <div class="p-timeline__tip-time">{{ label(hovered.start, true) }} – {{ label(hovered.end, true) }}</div>
          <div v-if="hovered.ok + hovered.errors === 0">No requests</div>
          <div v-else><b>{{ hovered.ok + hovered.errors }}</b> requests</div>
          <div v-if="hovered.errors" class="is-err"><b>{{ hovered.errors }}</b> errors</div>
          <div v-if="hovered.latency">avg <b>{{ hovered.latency }} ms</b></div>
        </div>
      </div>

      <p class="p-timeline__hint">Scroll to zoom · drag to select a range</p>
    </section>

    <section class="p-timeline__stats">
      <div v-for="stat in stats" :key="stat.label" class="p-timeline__stat">
        <span>{{ stat.label }}</span>
        <b :class="{ 'is-err': stat.tone === 'err' && stat.value !== '0' }">{{ stat.value }}</b>
      </div>
    </section>

    <section class="p-timeline__card">
      <div class="p-timeline__title">Hosts in range</div>

      <div class="p-timeline__hosts">
        <div v-for="row in hosts" :key="row.host" class="p-timeline__host">
          <span class="p-timeline__host-name">{{ row.host }}</span>
          <span class="p-timeline__meter"><i :style="{ width: `${Math.max(2, row.share * 100)}%` }" /></span>
          <span class="p-timeline__num">{{ row.count }}</span>
          <span class="p-timeline__num" :class="{ 'is-err': row.errors }">{{ row.errors }} err</span>
          <span class="p-timeline__num">{{ row.latency ? `${row.latency} ms` : '—' }}</span>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.p-timeline {
  flex: 1;
  min-height: 0;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 18px 20px 24px;
}

.p-timeline__empty {
  flex: 1;
  display: flex;
}

.p-timeline__empty > * {
  flex: 1;
}

.p-timeline__card {
  padding: 16px 18px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-timeline__head {
  display: flex;
  align-items: flex-start;
  gap: 24px;
  margin-bottom: 10px;
}

.p-timeline__title {
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 600;
}

.p-timeline__sub {
  margin-top: 3px;
  font-size: 12px;
  color: var(--fg-faint);
  font-variant-numeric: tabular-nums;
}

.p-timeline__legend {
  display: flex;
  gap: 14px;
  margin-top: 3px;
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-timeline__legend span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.p-timeline__legend i {
  width: 8px;
  height: 8px;
  border-radius: 2px;
}

.p-timeline__legend .is-ok {
  background: var(--fg-muted);
}

.p-timeline__legend .is-err {
  background: var(--err);
}

.p-timeline__legend .is-lat {
  border-radius: 50%;
  background: var(--accent);
}

.p-timeline__actions {
  display: flex;
  gap: 6px;
  margin-left: auto;
}

.p-timeline__frame {
  position: relative;
  cursor: crosshair;
  touch-action: none;
  user-select: none;
}

.p-timeline__frame svg {
  display: block;
}

.p-timeline__grid {
  stroke: var(--line-soft);
}

.p-timeline__bar {
  fill: rgba(237, 237, 237, 0.34);
  transition: fill var(--dur-fast) var(--ease);
}

.p-timeline__bar.is-hover {
  fill: rgba(237, 237, 237, 0.62);
}

.p-timeline__bar.is-err {
  fill: var(--err);
  opacity: 0.85;
}

.p-timeline__latency {
  fill: var(--accent);
  stroke: var(--surface-2);
  stroke-width: 1.5;
  transition: r var(--dur-fast) var(--ease-out);
}

.p-timeline__brush {
  fill: var(--accent-soft);
  stroke: var(--accent-strong);
}

.p-timeline__cursor {
  stroke: var(--line-strong);
  stroke-dasharray: 3 3;
}

.p-timeline__tick {
  font-size: 10.5px;
  fill: var(--fg-faint);
  font-variant-numeric: tabular-nums;
}

.p-timeline__tip {
  position: absolute;
  top: 0;
  translate: -50% 0;
  display: grid;
  gap: 2px;
  min-width: 150px;
  padding: 8px 10px;
  border-radius: var(--r-2);
  background: var(--floating);
  box-shadow: var(--shadow-floating);
  font-size: 12px;
  color: var(--fg-muted);
  pointer-events: none;
}

.p-timeline__tip b {
  color: var(--fg);
  font-weight: 600;
}

.p-timeline__tip .is-err b {
  color: var(--err);
}

.p-timeline__tip-time {
  font-size: 11px;
  color: var(--fg-faint);
  font-variant-numeric: tabular-nums;
}

.p-timeline__hint {
  margin: 6px 0 0;
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-timeline__stats {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
}

.p-timeline__stat {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-timeline__stat span {
  font-size: 12px;
  color: var(--fg-faint);
}

.p-timeline__stat b {
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.is-err {
  color: var(--err);
}

.p-timeline__hosts {
  display: grid;
  gap: 2px;
  margin-top: 10px;
}

.p-timeline__host {
  display: grid;
  grid-template-columns: minmax(140px, 1.2fr) 2fr 60px 64px 72px;
  align-items: center;
  gap: 14px;
  height: 32px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 12.5px;
}

.p-timeline__host:hover {
  background: var(--hover);
}

.p-timeline__host-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--fg);
}

.p-timeline__meter {
  height: 6px;
  border-radius: 3px;
  background: rgba(255, 255, 255, 0.05);
  overflow: hidden;
}

.p-timeline__meter i {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: var(--fg-subtle);
}

.p-timeline__num {
  text-align: right;
  color: var(--fg-subtle);
  font-variant-numeric: tabular-nums;
}
</style>

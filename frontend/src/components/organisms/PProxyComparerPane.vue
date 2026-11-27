<script setup lang="ts">
/**
 * Comparer: a side-by-side line diff of two captured exchanges.
 *
 * Flows are picked from history (right click → Compare). Either the
 * requests or the responses are compared, as full messages or bodies
 * only. Changed lines are paired, removed lines show on the left and
 * added lines on the right, and ↑/↓ (or the arrows) jump between changes.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, nextTick, ref } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import type { FlowDetail, MessageBody } from '@/api/types'
import { useComparerStore, type ComparerSide } from '@/stores/comparer'
import { diffLines } from '@/utils/diff'
import { requestHead, responseHead } from '@/utils/httpMessage'
import { prettyJson } from '@/utils/httpSyntax'

const comparer = useComparerStore()

const part = useLocalStorage<'request' | 'response'>('phantom.comparer.part', 'response')
const bodyOnly = useLocalStorage<boolean>('phantom.comparer.bodyOnly', false)
const pretty = useLocalStorage<boolean>('phantom.comparer.pretty', true)

const rowsEl = ref<HTMLElement | null>(null)
const cursor = ref<number>(-1)

function bodyText(body: MessageBody | null): string {
  if (!body?.content) {
    return ''
  }

  if (body.encoding === 'base64') {
    return `[binary body · ${body.size} bytes]`
  }

  return pretty.value ? (prettyJson(body.content) ?? body.content) : body.content
}

function textOf(flow: FlowDetail | null): string {
  if (!flow) {
    return ''
  }

  const head = part.value === 'request' ? requestHead(flow) : responseHead(flow)
  const body = bodyText(part.value === 'request' ? flow.request_body : flow.response_body)

  if (bodyOnly.value) {
    return body
  }

  return body ? `${head}\n\n${body}` : head
}

const result = computed(() => diffLines(textOf(comparer.left), textOf(comparer.right)))

const changes = computed<number[]>(() =>
  result.value.rows.reduce<number[]>((list, row, index) => {
    if (row.kind !== 'same' && (index === 0 || result.value.rows[index - 1]?.kind === 'same')) {
      list.push(index)
    }

    return list
  }, []),
)

const identical = computed<boolean>(() => !result.value.added && !result.value.removed && !result.value.changed)

function label(flow: FlowDetail): string {
  try {
    const url = new URL(flow.url)

    return `${url.host}${url.pathname}${url.search}`
  } catch {
    return flow.url
  }
}

async function jump(step: number): Promise<void> {
  if (!changes.value.length) {
    return
  }

  const list = changes.value
  const next =
    step > 0
      ? (list.find((index) => index > cursor.value) ?? list[0]!)
      : ([...list].reverse().find((index) => index < cursor.value) ?? list[list.length - 1]!)

  cursor.value = next

  await nextTick()
  rowsEl.value?.querySelector(`[data-row="${next}"]`)?.scrollIntoView({ block: 'center', behavior: 'smooth' })
}

function clear(side: ComparerSide): void {
  comparer.clear(side)
  cursor.value = -1
}
</script>

<template>
  <div class="p-compare">
    <div class="p-compare__bar">
      <div class="p-compare__slots">
        <div v-for="side in (['left', 'right'] as const)" :key="side" class="p-compare__slot" :class="{ 'is-empty': !comparer[side] }">
          <span class="p-compare__side">{{ side === 'left' ? 'A' : 'B' }}</span>

          <template v-if="comparer[side]">
            <span class="tok-method" :class="`tok-method-${comparer[side]!.method.toLowerCase()}`">{{ comparer[side]!.method }}</span>
            <span class="p-compare__url" :title="comparer[side]!.url">{{ label(comparer[side]!) }}</span>
            <span v-if="comparer[side]!.status_code" class="tok-status" :class="`tok-status-${String(comparer[side]!.status_code)[0]}`">
              {{ comparer[side]!.status_code }}
            </span>
            <button type="button" class="p-compare__x" :aria-label="`Clear ${side === 'left' ? 'A' : 'B'}`" @click="clear(side)">
              <PIcon name="close" :size="12" />
            </button>
          </template>

          <span v-else class="p-compare__hint">Right-click a request → Compare</span>
        </div>

        <button type="button" class="p-compare__swap" aria-label="Swap A and B" title="Swap A and B" :disabled="!comparer.left && !comparer.right" @click="comparer.swap()">
          ⇄
        </button>
      </div>

      <div class="p-compare__controls">
        <div class="p-compare__segments" role="tablist" aria-label="Part to compare">
          <button type="button" role="tab" :aria-selected="part === 'request'" :class="{ 'is-active': part === 'request' }" @click="part = 'request'">Requests</button>
          <button type="button" role="tab" :aria-selected="part === 'response'" :class="{ 'is-active': part === 'response' }" @click="part = 'response'">Responses</button>
        </div>

        <button type="button" class="p-compare__toggle" :class="{ 'is-on': bodyOnly }" :aria-pressed="bodyOnly" @click="bodyOnly = !bodyOnly">
          Body only
        </button>
        <button type="button" class="p-compare__toggle" :class="{ 'is-on': pretty }" :aria-pressed="pretty" @click="pretty = !pretty">
          Format JSON
        </button>

        <span class="p-compare__spacer" />

        <template v-if="comparer.left && comparer.right">
          <span v-if="identical" class="p-compare__same">
            <PIcon name="check" :size="12" /> Identical
          </span>
          <span v-else class="p-compare__stats">
            <b class="is-add">+{{ result.added }}</b>
            <b class="is-del">−{{ result.removed }}</b>
            <b class="is-chg">~{{ result.changed }}</b>
          </span>

          <button type="button" class="p-compare__nav" aria-label="Previous change" :disabled="!changes.length" @click="jump(-1)">↑</button>
          <button type="button" class="p-compare__nav" aria-label="Next change" :disabled="!changes.length" @click="jump(1)">↓</button>
        </template>
      </div>
    </div>

    <div v-if="!comparer.left || !comparer.right" class="p-compare__empty">
      <PEmptyTorii
        title="Pick two requests"
        hint="In History, right-click a request and choose Compare, then do the same with a second one. The diff appears here."
      />
    </div>

    <div v-else ref="rowsEl" class="p-compare__rows" role="table" aria-label="Line diff">
      <p v-if="result.truncated" class="p-compare__note">Only the first 4000 lines of each message are compared.</p>

      <div
        v-for="(row, index) in result.rows"
        :key="index"
        class="p-compare__row"
        :class="[`is-${row.kind}`, { 'is-cursor': index === cursor }]"
        :data-row="index"
        role="row"
      >
        <span class="p-compare__no">{{ row.leftNo ?? '' }}</span>
        <span class="p-compare__cell is-left">{{ row.left ?? '' }}</span>
        <span class="p-compare__no">{{ row.rightNo ?? '' }}</span>
        <span class="p-compare__cell is-right">{{ row.right ?? '' }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.p-compare {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-compare__bar {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px 12px 16px;
  border-bottom: 1px solid var(--line);
}

.p-compare__slots {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto;
  gap: 8px;
}

.p-compare__slot {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 40px;
  min-width: 0;
  padding: 0 6px 0 8px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
}

.p-compare__slot.is-empty {
  box-shadow: inset 0 0 0 1px var(--line);
  background: transparent;
  border: 1px dashed var(--line-strong);
}

.p-compare__side {
  width: 22px;
  height: 22px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: var(--surface-3);
  font-size: 11px;
  font-weight: 700;
  color: var(--fg-muted);
}

.p-compare__slot .tok-method,
.p-compare__slot .tok-status {
  font-family: var(--font-mono);
  font-size: 11px;
}

.p-compare__url {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
}

.p-compare__hint {
  color: var(--fg-faint);
}

.p-compare__x,
.p-compare__nav {
  width: 26px;
  height: 26px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-compare__x:hover,
.p-compare__nav:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}

.p-compare__swap {
  width: 40px;
  height: 40px;
  border-radius: var(--r-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 16px;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    transform var(--dur) var(--ease-out);
}

.p-compare__swap:hover:not(:disabled) {
  color: var(--fg);
  transform: rotate(180deg);
}

.p-compare__controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-compare__segments {
  display: flex;
  gap: 2px;
  padding: 3px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-compare__segments button {
  height: 26px;
  padding: 0 12px;
  border-radius: 7px;
  font-size: 12.5px;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur) var(--ease);
}

.p-compare__segments button.is-active {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow: 0 0 0 1px var(--line-strong);
}

.p-compare__toggle {
  height: 30px;
  padding: 0 12px;
  border-radius: var(--r-full);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
  color: var(--fg-subtle);
  transition:
    background-color var(--dur) var(--ease),
    color var(--dur) var(--ease);
}

.p-compare__toggle.is-on {
  background: var(--active);
  color: var(--fg);
}

.p-compare__spacer {
  flex: 1;
}

.p-compare__stats {
  display: flex;
  gap: 10px;
  font-family: var(--font-mono);
  font-size: 12px;
}

.is-add {
  color: var(--ok);
}

.is-del {
  color: var(--err);
}

.is-chg {
  color: var(--warn);
}

.p-compare__same {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--ok);
}

.p-compare__empty {
  flex: 1;
  display: flex;
}

.p-compare__empty > * {
  flex: 1;
}

.p-compare__rows {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 8px 0 16px;
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.7;
}

.p-compare__note {
  margin: 0 16px 8px;
  font-family: var(--font-sans);
  font-size: 12px;
  color: var(--warn);
}

.p-compare__row {
  display: grid;
  grid-template-columns: 48px minmax(0, 1fr) 48px minmax(0, 1fr);
  content-visibility: auto;
  contain-intrinsic-size: auto 20px;
}

.p-compare__no {
  padding-right: 10px;
  text-align: right;
  color: var(--fg-faint);
  user-select: none;
  font-variant-numeric: tabular-nums;
}

.p-compare__cell {
  padding: 0 12px 0 6px;
  white-space: pre-wrap;
  word-break: break-all;
  color: var(--fg-muted);
}

.p-compare__cell.is-left {
  border-right: 1px solid var(--line);
}

.is-removed .is-left,
.is-changed .is-left {
  background: rgba(240, 122, 102, 0.1);
  color: var(--fg);
}

.is-added .is-right,
.is-changed .is-right {
  background: rgba(134, 199, 154, 0.1);
  color: var(--fg);
}

.is-changed .is-left {
  background: rgba(228, 169, 87, 0.08);
}

.is-changed .is-right {
  background: rgba(228, 169, 87, 0.12);
}

.p-compare__row.is-cursor .p-compare__no {
  color: var(--accent);
}
</style>

<script setup lang="ts">
/**
 * Comparer: a side-by-side diff of two captured exchanges.
 *
 * Flows are picked from history (right click → Compare). Requests or
 * responses are compared as full messages or bodies only. Changed lines
 * are paired and the exact characters that differ are highlighted.
 * Spacing differences can be ignored, noisy headers (Date, request ids)
 * left out, and long unchanged stretches fold away. Credentials in
 * headers are masked until revealed, and very long header values fold to
 * one line. Both sides live in one scroll container, so they always move
 * together. Secrets are masked with the shared redaction service; the
 * diff itself always runs on the original text, so masking never hides
 * or invents a difference.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, nextTick, ref, watch } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { FlowDetail, HeaderPair, MessageBody } from '@/api/types'
import { useComparerStore, type ComparerSide } from '@/stores/comparer'
import { diffLines, inlineDiff, type DiffRow, type InlinePart } from '@/utils/diff'
import { requestTarget, wireVersion } from '@/utils/httpMessage'
import { prettyJson } from '@/utils/httpSyntax'
import { findSecrets, maskText, maskUrl } from '@/utils/secrets'

type Display = { type: 'row'; row: DiffRow; index: number } | { type: 'gap'; start: number; count: number }

const DEFAULT_IGNORED = ['date', 'age', 'expires', 'last-modified', 'cf-ray', 'x-request-id', 'x-amzn-requestid', 'report-to', 'nel', 'server-timing']
const CONTEXT = 3
const FOLD_AT = 8
const LONG_LINE = 160

const comparer = useComparerStore()

const part = useLocalStorage<'request' | 'response'>('phantom.comparer.part', 'response')
const bodyOnly = useLocalStorage<boolean>('phantom.comparer.bodyOnly', false)
const pretty = useLocalStorage<boolean>('phantom.comparer.pretty', true)
const ignoreWhitespace = useLocalStorage<boolean>('phantom.comparer.ignoreWhitespace', false)
const collapse = useLocalStorage<boolean>('phantom.comparer.collapse', true)
const ignored = useLocalStorage<string[]>('phantom.comparer.ignoredHeaders', DEFAULT_IGNORED)

const reveal = ref<boolean>(false)
const openGaps = ref<Set<number>>(new Set())
const openLines = ref<Set<string>>(new Set())
const rowsEl = ref<HTMLElement | null>(null)
const cursor = ref<number>(-1)

const ignoredSet = computed<Set<string>>(() => new Set(ignored.value.map((name) => name.toLowerCase())))

function headersOf(flow: FlowDetail | null): HeaderPair[] {
  if (!flow) {
    return []
  }

  return part.value === 'request' ? flow.request_headers : flow.response_headers
}

/**
 * Header names present in either message, flagged when their values
 * differ, for the "Ignore headers" menu.
 */
const headerChoices = computed(() => {
  const left = new Map(headersOf(comparer.left).map(([name, value]) => [name.toLowerCase(), value]))
  const right = new Map(headersOf(comparer.right).map(([name, value]) => [name.toLowerCase(), value]))
  const names = [...new Set([...left.keys(), ...right.keys()])].sort()

  return names.map((name) => ({ name, differs: left.get(name) !== right.get(name) }))
})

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

  const body = bodyText(part.value === 'request' ? flow.request_body : flow.response_body)

  if (bodyOnly.value) {
    return body
  }

  const line =
    part.value === 'request'
      ? `${flow.method} ${requestTarget(flow)} ${wireVersion(flow.http_version)}`
      : flow.status_code === null
        ? ''
        : `${wireVersion(flow.http_version)} ${flow.status_code}`

  const headers = headersOf(flow)
    .filter(([name]) => !ignoredSet.value.has(name.toLowerCase()))
    .map(([name, value]) => `${name}: ${value}`)

  const head = [line, ...headers].filter(Boolean).join('\n')

  return body ? `${head}\n\n${body}` : head
}

const hiddenHeaders = computed<number>(() =>
  bodyOnly.value ? 0 : headerChoices.value.filter((choice) => ignoredSet.value.has(choice.name)).length,
)

const result = computed(() => diffLines(textOf(comparer.left), textOf(comparer.right), { ignoreWhitespace: ignoreWhitespace.value }))

watch(result, () => {
  openGaps.value = new Set()
  cursor.value = -1
})

/**
 * Rows to render: long runs of unchanged lines fold into one gap row,
 * keeping a few lines of context around each change.
 */
const display = computed<Display[]>(() => {
  const rows = result.value.rows
  const list: Display[] = []

  let index = 0

  while (index < rows.length) {
    if (rows[index]!.kind !== 'same' || !collapse.value || identical.value) {
      list.push({ type: 'row', row: rows[index]!, index })
      index += 1

      continue
    }

    let end = index

    while (end < rows.length && rows[end]!.kind === 'same') end += 1

    const lead = index === 0 ? 0 : CONTEXT
    const tail = end === rows.length ? 0 : CONTEXT
    const hidden = end - index - lead - tail

    if (hidden >= FOLD_AT && !openGaps.value.has(index + lead)) {
      for (let k = index; k < index + lead; k++) list.push({ type: 'row', row: rows[k]!, index: k })

      list.push({ type: 'gap', start: index + lead, count: hidden })

      for (let k = end - tail; k < end; k++) list.push({ type: 'row', row: rows[k]!, index: k })
    } else {
      for (let k = index; k < end; k++) list.push({ type: 'row', row: rows[k]!, index: k })
    }

    index = end
  }

  return list
})

const changes = computed<number[]>(() =>
  result.value.rows.reduce<number[]>((list, row, index) => {
    if (row.kind !== 'same' && (index === 0 || result.value.rows[index - 1]?.kind === 'same')) {
      list.push(index)
    }

    return list
  }, []),
)

const identical = computed<boolean>(() => !result.value.added && !result.value.removed && !result.value.changed)

/**
 * What a cell shows: masked credentials, a folded long value, or the
 * line with its changed characters marked.
 */
function cell(row: DiffRow, side: 'left' | 'right', index: number): { parts: InlinePart[]; masked: boolean; folded: boolean } {
  const text = (side === 'left' ? row.left : row.right) ?? ''

  if (!reveal.value && findSecrets(text).length) {
    return { parts: [{ text: maskText(text), changed: row.kind === 'changed' }], masked: true, folded: false }
  }

  const key = `${index}:${side}`

  if (text.length > LONG_LINE && !openLines.value.has(key)) {
    return { parts: [{ text: `${text.slice(0, LONG_LINE)}…`, changed: row.kind === 'changed' }], masked: false, folded: true }
  }

  if (row.kind === 'changed' && row.left !== null && row.right !== null) {
    const inline = inlineDiff(row.left, row.right)

    return { parts: side === 'left' ? inline.left : inline.right, masked: false, folded: false }
  }

  return { parts: [{ text, changed: false }], masked: false, folded: false }
}

function unfold(index: number, side: 'left' | 'right'): void {
  openLines.value = new Set(openLines.value).add(`${index}:${side}`)
}

function openGap(start: number): void {
  openGaps.value = new Set(openGaps.value).add(start)
}

function toggleIgnored(name: string): void {
  ignored.value = ignoredSet.value.has(name) ? ignored.value.filter((item) => item.toLowerCase() !== name) : [...ignored.value, name]
}

function label(flow: FlowDetail): string {
  try {
    const url = new URL(flow.url)

    return maskUrl(`${url.host}${url.pathname}${url.search}`)
  } catch {
    return maskUrl(flow.url)
  }
}

async function jump(step: number): Promise<void> {
  const list = changes.value

  if (!list.length) {
    return
  }

  const next =
    step > 0
      ? (list.find((index) => index > cursor.value) ?? list[0]!)
      : ([...list].reverse().find((index) => index < cursor.value) ?? list[list.length - 1]!)

  cursor.value = next

  const gap = display.value.find((item) => item.type === 'gap' && next >= item.start && next < item.start + item.count)

  if (gap?.type === 'gap') {
    openGap(gap.start)
  }

  await nextTick()
  rowsEl.value?.querySelector(`[data-row="${next}"]`)?.scrollIntoView({ block: 'center', behavior: 'smooth' })
}

function clear(side: ComparerSide): void {
  comparer.clear(side)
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
            <span class="p-compare__url" :title="maskUrl(comparer[side]!.url)">{{ label(comparer[side]!) }}</span>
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

        <button type="button" class="p-compare__toggle" :class="{ 'is-on': bodyOnly }" :aria-pressed="bodyOnly" @click="bodyOnly = !bodyOnly">Body only</button>
        <button type="button" class="p-compare__toggle" :class="{ 'is-on': pretty }" :aria-pressed="pretty" @click="pretty = !pretty">Format JSON</button>
        <button type="button" class="p-compare__toggle" :class="{ 'is-on': ignoreWhitespace }" :aria-pressed="ignoreWhitespace" @click="ignoreWhitespace = !ignoreWhitespace">Ignore whitespace</button>
        <button type="button" class="p-compare__toggle" :class="{ 'is-on': collapse }" :aria-pressed="collapse" @click="collapse = !collapse">Fold unchanged</button>

        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <button type="button" class="p-compare__toggle" :class="{ 'is-on': hiddenHeaders }" :disabled="bodyOnly">
              Ignore headers
              <span v-if="hiddenHeaders" class="p-compare__badge">{{ hiddenHeaders }}</span>
            </button>
          </DropdownMenuTrigger>

          <DropdownMenuContent align="start" class="max-h-80 w-64">
            <DropdownMenuLabel class="p-compare__menu-label">Leave out of the diff</DropdownMenuLabel>

            <DropdownMenuCheckboxItem
              v-for="choice in headerChoices"
              :key="choice.name"
              :model-value="ignoredSet.has(choice.name)"
              @select.prevent="toggleIgnored(choice.name)"
            >
              <span class="font-mono text-xs">{{ choice.name }}</span>
              <span v-if="choice.differs" class="p-compare__differs">differs</span>
            </DropdownMenuCheckboxItem>

            <DropdownMenuSeparator class="bg-hair" />
            <DropdownMenuItem @select="ignored = [...DEFAULT_IGNORED]">Reset to defaults</DropdownMenuItem>
            <DropdownMenuItem @select="ignored = []">Ignore none</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        <button
          type="button"
          class="p-compare__toggle"
          :class="{ 'is-warn': reveal }"
          :aria-pressed="reveal"
          :title="reveal ? 'Hide credentials again' : 'Show masked credentials'"
          @click="reveal = !reveal"
        >
          <PIcon name="eye" :size="12" />
          {{ reveal ? 'Secrets shown' : 'Secrets hidden' }}
        </button>

        <span class="p-compare__spacer" />

        <template v-if="comparer.left && comparer.right">
          <span v-if="identical" class="p-compare__same"><PIcon name="check" :size="12" /> Identical</span>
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
      <p v-if="hiddenHeaders" class="p-compare__note is-quiet">{{ hiddenHeaders }} ignored {{ hiddenHeaders === 1 ? 'header is' : 'headers are' }} left out.</p>

      <template v-for="item in display" :key="item.type === 'row' ? `r${item.index}` : `g${item.start}`">
        <button v-if="item.type === 'gap'" type="button" class="p-compare__gap" @click="openGap(item.start)">
          ⋯ {{ item.count }} unchanged {{ item.count === 1 ? 'line' : 'lines' }}
        </button>

        <div
          v-else
          class="p-compare__row"
          :class="[`is-${item.row.kind}`, { 'is-cursor': item.index === cursor }]"
          :data-row="item.index"
          role="row"
        >
          <template v-for="side in (['left', 'right'] as const)" :key="side">
            <span class="p-compare__no">{{ side === 'left' ? (item.row.leftNo ?? '') : (item.row.rightNo ?? '') }}</span>
            <span class="p-compare__cell" :class="`is-${side}`">
              <template v-for="(piece, k) in cell(item.row, side, item.index).parts" :key="k">
                <mark v-if="piece.changed && item.row.kind === 'changed'" class="p-compare__mark" :class="`is-${side}`">{{ piece.text }}</mark>
                <template v-else>{{ piece.text }}</template>
              </template>
              <button v-if="cell(item.row, side, item.index).folded" type="button" class="p-compare__more" @click="unfold(item.index, side)">
                show all
              </button>
              <span v-if="cell(item.row, side, item.index).masked" class="p-compare__lock"><PIcon name="lock" :size="10" /></span>
            </span>
          </template>
        </div>
      </template>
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
  background: transparent;
  box-shadow: none;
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
  gap: 6px;
  flex-wrap: wrap;
}

.p-compare__segments {
  display: flex;
  gap: 2px;
  padding: 3px;
  margin-right: 4px;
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
  display: inline-flex;
  align-items: center;
  gap: 6px;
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

.p-compare__toggle:hover:not(:disabled) {
  color: var(--fg-muted);
}

.p-compare__toggle:disabled {
  opacity: 0.5;
}

.p-compare__toggle.is-on {
  background: var(--active);
  color: var(--fg);
}

.p-compare__toggle.is-warn {
  background: var(--sev-medium-bg);
  box-shadow: none;
  color: var(--warn);
}

.p-compare__badge {
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.1);
  font-size: 11px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.p-compare__menu-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-compare__differs {
  margin-left: auto;
  font-size: 10.5px;
  color: var(--warn);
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

.p-compare__note.is-quiet {
  color: var(--fg-faint);
}

.p-compare__row {
  display: grid;
  grid-template-columns: 48px minmax(0, 1fr) 48px minmax(0, 1fr);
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

.is-removed .is-left {
  background: rgba(240, 122, 102, 0.1);
  color: var(--fg);
}

.is-added .is-right {
  background: rgba(134, 199, 154, 0.1);
  color: var(--fg);
}

.is-changed .p-compare__cell {
  background: rgba(228, 169, 87, 0.06);
  color: var(--fg);
}

.p-compare__mark {
  border-radius: 3px;
  color: var(--fg);
}

.p-compare__mark.is-left {
  background: rgba(240, 122, 102, 0.32);
}

.p-compare__mark.is-right {
  background: rgba(134, 199, 154, 0.32);
}

.p-compare__more {
  margin-left: 6px;
  padding: 0 6px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.07);
  font-family: var(--font-sans);
  font-size: 11px;
  color: var(--fg-subtle);
}

.p-compare__more:hover {
  color: var(--fg);
}

.p-compare__lock {
  margin-left: 6px;
  color: var(--fg-faint);
}

.p-compare__gap {
  display: block;
  width: calc(100% - 24px);
  margin: 4px 12px;
  padding: 4px 0;
  border-radius: var(--r-2);
  background: var(--surface-2);
  font-family: var(--font-sans);
  font-size: 12px;
  color: var(--fg-faint);
  text-align: center;
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-compare__gap:hover {
  color: var(--fg);
  background: var(--surface-3);
}

.p-compare__row.is-cursor .p-compare__no {
  color: var(--accent);
}
</style>

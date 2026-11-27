<script setup lang="ts">
/**
 * Repeater: edit a raw HTTP request and resend it through the backend,
 * with the response beside it.
 *
 * Each request lives in a tab showing its method, path and the status of
 * the last response; tabs can be renamed (double-click) and closed
 * (hover ×, middle click). The request is written as raw HTTP with an
 * absolute URL on the request line; a relative target is resolved with the
 * tab's scheme and the Host header. Content-Length is dropped because the
 * backend recomputes it. Out-of-scope URLs are rejected by the backend and
 * its message is shown inline. Ctrl/⌘+Enter sends.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, nextTick, ref } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import PButton from '../atoms/PButton.vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import PMessageView from './PMessageView.vue'
import { formatBytes } from '@/utils/format'
import { responseHead, wireVersion } from '@/utils/httpMessage'
import { useProxyStore } from '@/stores/proxy'
import type { FlowDetail, HeaderPair, ReplayInput } from '@/api/types'

interface RepeaterTab {
  id:       number
  name:     string | null
  scheme:   string
  raw:      string
  note:     string | null
  response: FlowDetail | null
  error:    string | null
  sending:  boolean
}

interface Parsed {
  input: ReplayInput | null
  error: string | null
}

interface TabInfo {
  method: string
  path:   string
  host:   string
}

const NEW_REQUEST = ['GET https://example.com/ HTTP/1.1', 'User-Agent: Phantom', 'Accept: */*', '', ''].join('\n')

const proxy = useProxyStore()

const tabs = ref<RepeaterTab[]>([])
const activeId = ref<number | null>(null)
const renamingId = ref<number | null>(null)
const split = ref<HTMLElement | null>(null)
const ratio = useLocalStorage<number>('phantom.repeater.ratio', 0.5)
const resizing = ref<boolean>(false)

let nextId = 1

const active = computed<RepeaterTab | undefined>(() => tabs.value.find((tab) => tab.id === activeId.value))

const parsed = computed<Parsed>(() => (active.value ? parse(active.value) : { input: null, error: null }))

const count = computed<number>(() => tabs.value.length)

/**
 * Parse a tab's raw HTTP text into a replay request.
 */
function parse(tab: RepeaterTab): Parsed {
  const lines = tab.raw.replace(/\r\n/g, '\n').split('\n')
  const start = lines.findIndex((line) => line.trim() !== '')

  if (start === -1) {
    return { input: null, error: null }
  }

  const [method = '', target = ''] = (lines[start] ?? '').trim().split(/\s+/)

  if (!method || !target) {
    return { input: null, error: 'The first line must be "METHOD URL HTTP/1.1"' }
  }

  const headers: HeaderPair[] = []

  let index = start + 1

  for (; index < lines.length; index++) {
    const line = lines[index] ?? ''

    if (line.trim() === '') {
      break
    }

    const colon = line.indexOf(':')

    if (colon <= 0) {
      return { input: null, error: `Line ${index + 1} is not a "Name: value" header` }
    }

    headers.push([line.slice(0, colon).trim(), line.slice(colon + 1).trim()])
  }

  const body = lines.slice(index + 1).join('\n')

  let url = target

  if (!/^https?:\/\//i.test(target)) {
    const host = headers.find(([key]) => key.toLowerCase() === 'host')?.[1]

    if (!host) {
      return { input: null, error: 'Use an absolute URL or add a Host header' }
    }

    url = `${tab.scheme}://${host}${target.startsWith('/') ? '' : '/'}${target}`
  }

  return {
    input: {
      method:  method.toUpperCase(),
      url,
      headers: headers.filter(([key]) => key.toLowerCase() !== 'content-length'),
      body:    body === '' ? null : body,
    },
    error: null,
  }
}

/**
 * Method, path and host shown on a tab.
 */
function info(tab: RepeaterTab): TabInfo {
  const input = parse(tab).input

  if (!input) {
    return { method: '—', path: 'New request', host: '' }
  }

  try {
    const url = new URL(input.url)

    return { method: input.method, path: `${url.pathname}${url.search}` || '/', host: url.host }
  } catch {
    return { method: input.method, path: input.url, host: '' }
  }
}

function statusClass(tab: RepeaterTab): string {
  if (tab.error || tab.response?.error) {
    return 'is-err'
  }

  const code = tab.response?.status_code

  return code ? `is-${String(code)[0]}` : ''
}

function addTab(raw = NEW_REQUEST, scheme = 'https', note: string | null = null): RepeaterTab {
  const tab: RepeaterTab = { id: nextId++, name: null, scheme, raw, note, response: null, error: null, sending: false }

  tabs.value.push(tab)
  activeId.value = tab.id

  return tabs.value[tabs.value.length - 1] as RepeaterTab
}

function closeTab(id: number): void {
  const index = tabs.value.findIndex((tab) => tab.id === id)

  tabs.value = tabs.value.filter((tab) => tab.id !== id)

  if (activeId.value === id) {
    activeId.value = tabs.value[Math.min(index, tabs.value.length - 1)]?.id ?? null
  }
}

async function startRename(tab: RepeaterTab): Promise<void> {
  renamingId.value = tab.id

  await nextTick()
  document.querySelector<HTMLInputElement>(`[data-rename="${tab.id}"]`)?.select()
}

function finishRename(tab: RepeaterTab, value: string): void {
  tab.name = value.trim() || null
  renamingId.value = null
}

/**
 * Open a captured flow in a new tab, optionally sending it right away.
 */
function open(flow: FlowDetail, send = false): void {
  const lines = [`${flow.method} ${flow.url} ${wireVersion(flow.http_version)}`]

  for (const [key, value] of flow.request_headers) {
    lines.push(`${key}: ${value}`)
  }

  const body = flow.request_body

  let note: string | null = null
  let text = ''

  if (body && body.size > 0) {
    if (body.encoding === 'base64') {
      note = 'The captured body is binary and was not loaded.'
    } else {
      text = body.content
      note = body.truncated ? 'The captured body was truncated; only the stored part is loaded.' : null
    }
  }

  const tab = addTab(`${lines.join('\n')}\n\n${text}`, flow.scheme, note)

  if (send) {
    void sendTab(tab)
  }
}

async function sendTab(tab: RepeaterTab): Promise<void> {
  const { input, error } = parse(tab)

  if (!input) {
    tab.error = error ?? 'Write a request first'

    return
  }

  tab.sending = true
  tab.error = null

  try {
    tab.response = await proxy.replay(input)
  } catch (failure) {
    tab.response = null
    tab.error = failure instanceof Error ? failure.message : 'Replay failed'
  } finally {
    tab.sending = false
  }
}

function send(): void {
  if (active.value && !active.value.sending) {
    void sendTab(active.value)
  }
}

/**
 * Drag the divider between the request editor and the response.
 */
function onDividerDown(event: PointerEvent): void {
  const box = split.value?.getBoundingClientRect()

  if (!box) {
    return
  }

  event.preventDefault()
  resizing.value = true
  document.body.classList.add('is-resizing')

  const onMove = (move: PointerEvent): void => {
    ratio.value = Math.min(0.75, Math.max(0.25, (move.clientX - box.left) / box.width))
  }

  const onUp = (): void => {
    resizing.value = false
    document.body.classList.remove('is-resizing')
    window.removeEventListener('pointermove', onMove)
    window.removeEventListener('pointerup', onUp)
  }

  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
}

defineExpose({ open, count })
</script>

<template>
  <div class="p-repeater">
    <div class="p-repeater__bar">
      <TransitionGroup name="p-repeater__tab" tag="div" class="p-repeater__tabs" role="tablist" aria-label="Repeater requests">
        <div
          v-for="tab in tabs"
          :key="tab.id"
          class="p-repeater__tab"
          :class="{ 'is-active': tab.id === activeId }"
          role="tab"
          :aria-selected="tab.id === activeId"
          tabindex="0"
          :title="info(tab).host ? `${info(tab).method} ${info(tab).host}${info(tab).path}` : undefined"
          @click="activeId = tab.id"
          @dblclick="startRename(tab)"
          @auxclick.middle="closeTab(tab.id)"
          @keydown.enter="activeId = tab.id"
        >
          <span class="p-repeater__dot" :class="statusClass(tab)">
            <span v-if="tab.sending" class="p-repeater__spin" />
          </span>

          <span class="p-repeater__method tok-method" :class="`tok-method-${info(tab).method.toLowerCase()}`">{{ info(tab).method }}</span>

          <input
            v-if="renamingId === tab.id"
            class="p-repeater__rename"
            :data-rename="tab.id"
            :value="tab.name ?? info(tab).path"
            aria-label="Tab name"
            @keydown.enter="finishRename(tab, ($event.target as HTMLInputElement).value)"
            @keydown.esc="renamingId = null"
            @blur="finishRename(tab, ($event.target as HTMLInputElement).value)"
            @click.stop
          />
          <span v-else class="p-repeater__name">{{ tab.name ?? info(tab).path }}</span>

          <button type="button" class="p-repeater__close" aria-label="Close tab" @click.stop="closeTab(tab.id)">
            <PIcon name="close" :size="11" />
          </button>
        </div>
      </TransitionGroup>

      <button type="button" class="p-repeater__add" aria-label="New request" title="New request" @click="addTab()">
        <PIcon name="plus" :size="14" />
      </button>

      <span class="p-repeater__spacer" />

      <PButton v-if="active" variant="accent" :disabled="active.sending || !parsed.input" @click="send">
        <template #icon><PIcon name="play" :size="12" /></template>
        {{ active.sending ? 'Sending…' : 'Send' }}
        <kbd class="p-repeater__kbd">Ctrl ↵</kbd>
      </PButton>
    </div>

    <div v-if="!active" class="p-repeater__empty">
      <PEmptyTorii title="Nothing to repeat" hint="Right-click a request in History and choose Send to Repeater, or write one from scratch.">
        <template #action>
          <PButton variant="secondary" @click="addTab()">
            <template #icon><PIcon name="plus" :size="12" /></template>
            New request
          </PButton>
        </template>
      </PEmptyTorii>
    </div>

    <div
      v-else
      ref="split"
      class="p-repeater__split"
      :class="{ 'is-resizing': resizing }"
      :style="{ gridTemplateColumns: `minmax(0, ${ratio}fr) 10px minmax(0, ${1 - ratio}fr)` }"
    >
      <section class="p-repeater__card" @keydown.ctrl.enter.prevent="send" @keydown.meta.enter.prevent="send">
        <PMessageView v-model="active.raw" editable label="Request" />

        <footer class="p-repeater__foot" :class="{ 'is-err': parsed.error }">
          {{ parsed.error ?? active.note ?? 'Edit the request and press Ctrl ↵ to send' }}
        </footer>
      </section>

      <div
        class="p-repeater__divider"
        role="separator"
        aria-orientation="vertical"
        aria-label="Resize request and response"
        @pointerdown="onDividerDown"
        @dblclick="ratio = 0.5"
      />

      <section class="p-repeater__card">
        <div v-if="active.error" class="p-repeater__state is-err">
          <PIcon name="close" :size="14" />
          {{ active.error }}
        </div>

        <div v-else-if="active.response?.error" class="p-repeater__state is-err">
          <PIcon name="close" :size="14" />
          Request failed: {{ active.response.error }}
        </div>

        <template v-else-if="active.response">
          <PMessageView
            :label="`Response · ${active.response.duration_ms ?? 0} ms · ${formatBytes(active.response.response_size)}`"
            :head="responseHead(active.response)"
            :body="active.response.response_body"
            :mime="active.response.mime_type"
          />
        </template>

        <div v-else-if="active.sending" class="p-repeater__loading">
          <div v-for="line in 8" :key="line" class="phantom-skeleton" :style="{ width: `${90 - line * 7}%` }" />
        </div>

        <div v-else class="p-repeater__state">Send the request to see the response.</div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.p-repeater {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-repeater__bar {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 56px;
  flex-shrink: 0;
  padding: 0 12px;
}

.p-repeater__tabs {
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: none;
}

.p-repeater__tab {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 34px;
  max-width: 240px;
  padding: 0 6px 0 10px;
  flex-shrink: 0;
  border-radius: var(--r-3);
  color: var(--fg-subtle);
  cursor: pointer;
  outline: none;
  transition:
    background-color var(--dur) var(--ease),
    color var(--dur-fast) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.p-repeater__tab:hover {
  background: var(--hover);
  color: var(--fg-muted);
}

.p-repeater__tab:focus-visible {
  box-shadow: 0 0 0 2px var(--focus);
}

.p-repeater__tab.is-active {
  background: var(--surface-3);
  color: var(--fg);
  box-shadow:
    0 0 0 1px var(--line-strong),
    0 2px 6px rgba(0, 0, 0, 0.35);
}

.p-repeater__dot {
  position: relative;
  width: 7px;
  height: 7px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--fg-faint);
  opacity: 0.6;
}

.p-repeater__dot.is-2 {
  background: var(--ok);
  opacity: 1;
}

.p-repeater__dot.is-3 {
  background: var(--fg-muted);
  opacity: 1;
}

.p-repeater__dot.is-4 {
  background: var(--warn);
  opacity: 1;
}

.p-repeater__dot.is-5,
.p-repeater__dot.is-err {
  background: var(--err);
  opacity: 1;
}

.p-repeater__spin {
  position: absolute;
  inset: -3px;
  border-radius: 50%;
  border: 1.5px solid transparent;
  border-top-color: var(--accent);
  animation: p-repeater-spin 0.8s linear infinite;
}

.p-repeater__method {
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
}

.p-repeater__name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12.5px;
}

.p-repeater__rename {
  width: 140px;
  height: 24px;
  padding: 0 6px;
  border: 0;
  outline: none;
  border-radius: 6px;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  font-size: 12.5px;
  color: var(--fg);
}

.p-repeater__close {
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border-radius: 6px;
  color: var(--fg-faint);
  opacity: 0;
  transition:
    opacity var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-repeater__tab:hover .p-repeater__close,
.p-repeater__tab.is-active .p-repeater__close {
  opacity: 1;
}

.p-repeater__close:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-repeater__add {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-3);
  color: var(--fg-faint);
  box-shadow: inset 0 0 0 1px var(--line);
  transition:
    color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease),
    transform var(--dur-fast) var(--ease-out);
}

.p-repeater__add:hover {
  color: var(--fg);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-repeater__add:active {
  transform: scale(0.94);
}

.p-repeater__spacer {
  flex: 1;
}

.p-repeater__kbd {
  margin-left: 4px;
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.22);
  font-family: var(--font-sans);
  font-size: 10.5px;
  font-weight: 500;
}

.p-repeater__split {
  flex: 1;
  min-height: 0;
  display: grid;
  padding: 0 12px 12px;
}

.p-repeater__card {
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: hidden;
}

.p-repeater__divider {
  position: relative;
  cursor: col-resize;
}

.p-repeater__divider::after {
  content: '';
  position: absolute;
  left: 50%;
  top: 50%;
  width: 4px;
  height: 36px;
  translate: -50% -50%;
  border-radius: 2px;
  background: var(--line-strong);
  transition:
    background-color var(--dur-fast) var(--ease),
    height var(--dur) var(--ease-out);
}

.p-repeater__divider:hover::after,
.is-resizing .p-repeater__divider::after {
  height: 56px;
  background: var(--accent);
}

.p-repeater__foot {
  padding: 8px 14px;
  border-top: 1px solid var(--line-soft);
  font-size: 12px;
  color: var(--fg-faint);
}

.p-repeater__foot.is-err {
  color: var(--err);
}

.p-repeater__state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px;
  font-size: 13px;
  color: var(--fg-faint);
  text-align: center;
}

.p-repeater__state.is-err {
  color: var(--err);
}

.p-repeater__loading {
  display: grid;
  gap: 10px;
  padding: 18px 16px;
}

.p-repeater__loading > * {
  height: 12px;
}

.p-repeater__empty {
  flex: 1;
  display: flex;
}

.p-repeater__empty > * {
  flex: 1;
}

.p-repeater__tab-enter-active {
  transition:
    opacity 200ms var(--ease-out),
    transform 260ms var(--ease-out);
}

.p-repeater__tab-leave-active {
  transition:
    opacity 140ms var(--ease),
    transform 140ms var(--ease);
}

.p-repeater__tab-enter-from {
  opacity: 0;
  transform: translateY(-4px) scale(0.96);
}

.p-repeater__tab-leave-to {
  opacity: 0;
  transform: scale(0.94);
}

.p-repeater__tab-move {
  transition: transform 220ms var(--ease-out);
}

@keyframes p-repeater-spin {
  to {
    transform: rotate(360deg);
  }
}
</style>

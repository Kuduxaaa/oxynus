<script setup lang="ts">
/**
 * Proxy "Repeater" sub-pane: edit a raw HTTP request and resend it through
 * the backend, with the response side by side.
 *
 * Tabs are local to this session. The request is written as raw HTTP with
 * an absolute URL on the request line; a relative target is resolved with
 * the tab's scheme and the Host header. Content-Length is dropped before
 * sending because the backend recomputes it. The backend rejects URLs that
 * are out of the vault's scope and its message is shown inline.
 */

import { computed, ref } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import PButton from '../atoms/PButton.vue'
import PEmptyTorii from '../atoms/PEmptyTorii.vue'
import { formatBytes, statusColor } from '@/utils/format'
import { useProxyStore } from '@/stores/proxy'
import type { FlowDetail, HeaderPair, MessageBody, ReplayInput } from '@/api/types'

interface RepeaterTab {
  id: number
  scheme: string
  raw: string
  note: string | null
  response: FlowDetail | null
  error: string | null
  sending: boolean
}

interface Parsed {
  input: ReplayInput | null
  error: string | null
}

const PLACEHOLDER = 'GET https://host/path HTTP/1.1\nHeader-Name: value\n\nbody'

const proxy = useProxyStore()

const tabs = ref<RepeaterTab[]>([])

const activeId = ref<number | null>(null)

let nextId = 1

const active = computed<RepeaterTab | undefined>(() => tabs.value.find((t) => t.id === activeId.value))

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
      method: method.toUpperCase(),
      url,
      headers: headers.filter(([key]) => key.toLowerCase() !== 'content-length'),
      body: body === '' ? null : body,
    },
    error: null,
  }
}

function label(tab: RepeaterTab, index: number): string {
  const input = parse(tab).input

  if (!input) {
    return `#${index + 1} · new request`
  }

  let path = input.url

  try {
    const url = new URL(input.url)

    path = `${url.pathname}${url.search}`
  } catch {
    path = input.url
  }

  return `#${index + 1} · ${input.method} ${path.slice(0, 24)}`
}

function bodyText(body: MessageBody | null): string {
  if (!body || body.size === 0) {
    return ''
  }

  return body.encoding === 'base64' ? `[binary body, ${body.size.toLocaleString()} bytes]` : body.content
}

function versionOf(flow: FlowDetail): string {
  const version = flow.http_version

  if (!version) {
    return 'HTTP/1.1'
  }

  return version.toUpperCase().startsWith('HTTP') ? version : `HTTP/${version}`
}

/**
 * Raw text of a response for the right-hand column.
 */
function responseText(flow: FlowDetail): string {
  const head = [`${versionOf(flow)} ${flow.status_code ?? ''}`.trim()]

  for (const [key, value] of flow.response_headers) {
    head.push(`${key}: ${value}`)
  }

  const body = bodyText(flow.response_body)
  const note = flow.response_body?.truncated ? `\n\n[body truncated, ${flow.response_body.size.toLocaleString()} bytes in total]` : ''

  return body ? `${head.join('\n')}\n\n${body}${note}` : head.join('\n')
}

function addTab(raw = '', scheme = 'https', note: string | null = null): RepeaterTab {
  const tab: RepeaterTab = { id: nextId++, scheme, raw, note, response: null, error: null, sending: false }

  tabs.value.push(tab)
  activeId.value = tab.id

  return tabs.value[tabs.value.length - 1] as RepeaterTab
}

function closeTab(id: number): void {
  const index = tabs.value.findIndex((t) => t.id === id)

  tabs.value = tabs.value.filter((t) => t.id !== id)

  if (activeId.value === id) {
    activeId.value = tabs.value[Math.min(index, tabs.value.length - 1)]?.id ?? null
  }
}

/**
 * Open a captured flow in a new tab, optionally sending it right away.
 */
function open(flow: FlowDetail, send = false): void {
  const lines = [`${flow.method} ${flow.url} ${versionOf(flow)}`]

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

defineExpose({ open, count })
</script>

<template>
  <div class="p-proxy-repeater">
    <div class="p-proxy-repeater__tabs">
      <button
        v-for="(t, i) in tabs"
        :key="t.id"
        type="button"
        class="p-proxy-repeater__tab"
        :class="{ 'is-active': t.id === activeId }"
        @click="activeId = t.id"
      >
        {{ label(t, i) }}
        <span class="p-proxy-repeater__close" title="Close tab" @click.stop="closeTab(t.id)">
          <PIcon name="close" :size="9" />
        </span>
      </button>

      <button type="button" class="p-proxy-repeater__add" title="New request" @click="addTab()">
        <PIcon name="plus" :size="12" />
      </button>

      <span class="p-proxy-repeater__spacer" />

      <PButton
        v-if="active"
        variant="accent"
        size="sm"
        class="p-proxy-repeater__send"
        :disabled="active.sending || !parsed.input"
        @click="send"
      >
        <template #icon><PIcon name="play" :size="12" /></template>
        {{ active.sending ? 'Sending…' : 'Send' }}
      </PButton>
    </div>

    <div v-if="!active" class="p-proxy-repeater__empty">
      <PEmptyTorii
        title="Nothing to repeat"
        hint="Pick a request in History and choose To repeater, or write one from scratch."
      >
        <template #action>
          <PButton variant="secondary" @click="addTab()">
            <template #icon><PIcon name="plus" :size="12" /></template>
            New request
          </PButton>
        </template>
      </PEmptyTorii>
    </div>

    <div v-else class="p-proxy-repeater__split">
      <div class="p-proxy-repeater__col">
        <div class="p-proxy-repeater__col-head">
          <span class="label">Request</span>
          <span class="p-proxy-repeater__hint" :class="{ 'is-err': parsed.error }">
            {{ parsed.error ?? active.note ?? 'edit & resend · ctrl+enter' }}
          </span>
        </div>

        <textarea
          v-model="active.raw"
          class="p-proxy-repeater__editor"
          spellcheck="false"
          :placeholder="PLACEHOLDER"
          @keydown.ctrl.enter.prevent="send"
          @keydown.meta.enter.prevent="send"
        />
      </div>

      <div class="p-proxy-repeater__col p-proxy-repeater__col--right">
        <div class="p-proxy-repeater__col-head">
          <span class="label">Response</span>
          <span v-if="active.response && !active.response.error" class="p-proxy-repeater__meta">
            <span
              v-if="active.response.status_code !== null"
              :style="{ color: statusColor(active.response.status_code) }"
            >{{ active.response.status_code }}</span>
            <template v-if="active.response.duration_ms !== null">
              <span>·</span>
              <span>{{ active.response.duration_ms }}ms</span>
            </template>
            <span>·</span>
            <span>{{ formatBytes(active.response.response_size) }}</span>
          </span>
        </div>

        <pre v-if="active.error" class="p-proxy-repeater__pre p-proxy-repeater__pre--err">{{ active.error }}</pre>
        <pre v-else-if="active.response?.error" class="p-proxy-repeater__pre p-proxy-repeater__pre--err">Request failed: {{ active.response.error }}</pre>
        <pre v-else-if="active.response" class="p-proxy-repeater__pre">{{ responseText(active.response) }}</pre>
        <pre v-else class="p-proxy-repeater__pre p-proxy-repeater__pre--idle">{{ active.sending ? 'Waiting for response…' : 'Send the request to see the response.' }}</pre>
      </div>
    </div>
  </div>
</template>

<style scoped>
.p-proxy-repeater {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.p-proxy-repeater__tabs {
  display: flex;
  align-items: center;
  border-bottom: 1px solid var(--line);
  background: var(--bg-elev);
}

.p-proxy-repeater__tab {
  padding: 8px 14px;
  font-size: 11px;
  font-family: var(--font-mono);
  color: var(--fg-subtle);
  border-right: 1px solid var(--line);
  background: transparent;
  border-bottom: 1.5px solid transparent;
}

.p-proxy-repeater__tab.is-active {
  color: var(--fg);
  background: var(--bg);
  border-bottom-color: var(--accent);
}

.p-proxy-repeater__add {
  padding: 8px 12px;
  color: var(--fg-subtle);
}

.p-proxy-repeater__spacer {
  flex: 1;
}

.p-proxy-repeater__send {
  margin-right: 12px;
}

.p-proxy-repeater__split {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 1fr;
  min-height: 0;
}

.p-proxy-repeater__col {
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--line);
  min-height: 0;
}

.p-proxy-repeater__col--right {
  border-right: 0;
}

.p-proxy-repeater__col-head {
  padding: 6px 12px;
  border-bottom: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.p-proxy-repeater__hint {
  font-size: 10.5px;
  color: var(--fg-faint);
  font-family: var(--font-mono);
}

.p-proxy-repeater__meta {
  display: inline-flex;
  gap: 8px;
  font-size: 10.5px;
  color: var(--fg-subtle);
  font-family: var(--font-mono);
}

.p-proxy-repeater__editor,
.p-proxy-repeater__pre {
  flex: 1;
  margin: 0;
  padding: 14px;
  border: 0;
  outline: none;
  resize: none;
  background: var(--bg-sunken);
  color: var(--fg);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.7;
  overflow: auto;
}

.p-proxy-repeater__tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.p-proxy-repeater__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  border-radius: var(--r-1);
  color: var(--fg-faint);
  opacity: 0;
  transition: opacity var(--dur-fast) var(--ease), background var(--dur-fast) var(--ease);
}

.p-proxy-repeater__tab:hover .p-proxy-repeater__close,
.p-proxy-repeater__tab.is-active .p-proxy-repeater__close {
  opacity: 1;
}

.p-proxy-repeater__close:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-proxy-repeater__empty {
  flex: 1;
  display: flex;
  padding: 40px;
}

.p-proxy-repeater__hint.is-err {
  color: var(--err);
}

.p-proxy-repeater__pre {
  white-space: pre-wrap;
  word-break: break-all;
}

.p-proxy-repeater__pre--err {
  color: var(--err);
}

.p-proxy-repeater__pre--idle {
  color: var(--fg-faint);
}
</style>

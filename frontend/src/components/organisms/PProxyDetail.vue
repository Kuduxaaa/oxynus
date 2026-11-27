<script setup lang="ts">
/**
 * Detail of the selected exchange.
 *
 * A compact summary sits on top. Below it the request and the response
 * are kept clearly apart: either one at a time behind a segmented switch,
 * or both in Split layout as two separate cards with a draggable divider.
 * Cookies sent and set get their own view when there are any. The chosen
 * view, layout and split ratio are remembered as interface preferences.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import PButton from '../atoms/PButton.vue'
import PMessageView from './PMessageView.vue'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { API_BASE } from '@/api/http'
import { formatBytes } from '@/utils/format'
import { curlCommand, requestHead, responseHead } from '@/utils/httpMessage'
import type { FlowDetail } from '@/api/types'
import type { ProxyEntry } from '@/types'
import { maskText, maskUrl } from '@/utils/secrets'

type View = 'request' | 'response' | 'cookies'

interface Props {
  request: ProxyEntry
}

interface Cookie {
  name:   string
  value:  string
  domain: string
  flags:  string
}

const props = defineProps<Props>()

const emit = defineEmits<{ repeat: [send: boolean] }>()

const proxy = useProxyStore()
const ui = useUiStore()
const vaults = useVaultsStore()

const view = useLocalStorage<View>('phantom.detail.view', 'response')
const split = useLocalStorage<boolean>('phantom.detail.split', false)
const ratio = useLocalStorage<number>('phantom.detail.ratio', 0.45)

const stack = ref<HTMLElement | null>(null)
const resizing = ref<boolean>(false)

const flow = computed<FlowDetail | null>(() => (proxy.detail?.id === props.request.id ? proxy.detail : null))

const cookies = computed<Cookie[]>(() => {
  if (!flow.value) {
    return []
  }

  const sent = flow.value.request_headers
    .filter(([name]) => name.toLowerCase() === 'cookie')
    .flatMap(([, value]) => value.split(';'))
    .map((pair) => pair.trim())
    .filter(Boolean)
    .map((pair) => {
      const [name = '', ...rest] = pair.split('=')

      return { name, value: rest.join('='), domain: '—', flags: 'sent' }
    })

  const set = flow.value.response_headers
    .filter(([name]) => name.toLowerCase() === 'set-cookie')
    .map(([, value]) => {
      const [pair = '', ...attributes] = value.split(';').map((part) => part.trim())
      const [name = '', ...rest] = pair.split('=')
      const domain = attributes.find((attribute) => attribute.toLowerCase().startsWith('domain='))
      const flags = attributes.filter((attribute) => !attribute.includes('=')).join(' ')

      return { name, value: rest.join('='), domain: domain ? domain.slice(7) : '—', flags: flags || 'set' }
    })

  return [...sent, ...set]
})

const statusClass = computed<string>(() => `tok-status-${String(props.request.status)[0] ?? '0'}`)

const activeView = computed<View>(() => (view.value === 'cookies' && !cookies.value.length ? 'response' : view.value))

const showRequest = computed<boolean>(() => activeView.value === 'request' || (split.value && activeView.value !== 'cookies'))
const showResponse = computed<boolean>(() => activeView.value === 'response' || (split.value && activeView.value !== 'cookies'))

watch(split, (value) => {
  if (value && view.value === 'cookies') {
    view.value = 'response'
  }
})

function bodyUrl(part: 'request' | 'response'): string | null {
  return vaults.activeId === null ? null : `${API_BASE}/vaults/${vaults.activeId}/flows/${props.request.id}/body/${part}`
}

async function copyCurl(): Promise<void> {
  if (!flow.value) {
    return
  }

  const { command, binary } = curlCommand(flow.value)
  const text = maskText(command)
  const notes = [binary && 'binary body left out', text !== command && 'secrets redacted; right-click the request to copy them'].filter(Boolean)

  try {
    await navigator.clipboard.writeText(text)
    ui.notify(notes.length ? `Copied cURL command (${notes.join(', ')})` : 'Copied cURL command')
  } catch (error) {
    ui.fail(error)
  }
}

/**
 * Drag the divider between the request and response cards.
 */
function onDividerDown(event: PointerEvent): void {
  const box = stack.value?.getBoundingClientRect()

  if (!box) {
    return
  }

  event.preventDefault()
  resizing.value = true
  document.body.classList.add('is-resizing-rows')

  const onMove = (move: PointerEvent): void => {
    ratio.value = Math.min(0.8, Math.max(0.2, (move.clientY - box.top) / box.height))
  }

  const onUp = (): void => {
    resizing.value = false
    document.body.classList.remove('is-resizing-rows')
    window.removeEventListener('pointermove', onMove)
    window.removeEventListener('pointerup', onUp)
  }

  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
}

function onDividerKey(event: KeyboardEvent): void {
  if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
    event.preventDefault()
    ratio.value = Math.min(0.8, Math.max(0.2, ratio.value + (event.key === 'ArrowDown' ? 0.05 : -0.05)))
  }
}
</script>

<template>
  <aside class="p-detail">
    <header class="p-detail__head">
      <div class="p-detail__url" :title="maskUrl(`${request.scheme}://${request.host}${request.path}`)">
        <span class="tok-method" :class="`tok-method-${request.method.toLowerCase()}`">{{ request.method }}</span>
        <span class="p-detail__host">{{ request.host }}</span><span class="p-detail__path">{{ maskUrl(request.path) }}</span>
      </div>

      <div class="p-detail__meta">
        <span v-if="request.error" class="p-detail__badge is-err">Failed</span>
        <span v-else-if="request.status" class="p-detail__badge tok-status" :class="statusClass">{{ request.status }}</span>
        <span>{{ request.dur }} ms</span>
        <span>{{ formatBytes(request.size) }}</span>
        <span v-if="request.source === 'replay'" class="p-detail__badge">Replay</span>
        <span v-if="request.intercepted" class="p-detail__badge is-held">{{ request.edited ? 'Intercepted · edited' : 'Intercepted' }}</span>
      </div>

      <div class="p-detail__actions">
        <PButton size="sm" variant="secondary" :disabled="!flow" @click="emit('repeat', false)">
          <template #icon><PIcon name="arrow-right" :size="12" /></template>Repeater
        </PButton>
        <PButton size="sm" variant="ghost" :disabled="!flow" @click="emit('repeat', true)">
          <template #icon><PIcon name="refresh" :size="12" /></template>Replay
        </PButton>
        <PButton size="sm" variant="ghost" :disabled="!flow" @click="copyCurl">
          <template #icon><PIcon name="copy" :size="12" /></template>cURL
        </PButton>
      </div>
    </header>

    <div class="p-detail__switch">
      <div class="p-detail__segments" role="tablist" aria-label="Exchange part">
        <button
          type="button"
          role="tab"
          class="p-detail__segment"
          :class="{ 'is-active': activeView === 'request' || (split && activeView !== 'cookies') }"
          :aria-selected="activeView === 'request'"
          @click="view = 'request'"
        >
          Request
        </button>

        <button
          type="button"
          role="tab"
          class="p-detail__segment"
          :class="{ 'is-active': activeView === 'response' || (split && activeView !== 'cookies') }"
          :aria-selected="activeView === 'response'"
          @click="view = 'response'"
        >
          Response
          <span v-if="request.status" class="tok-status" :class="statusClass">{{ request.status }}</span>
        </button>

        <button
          v-if="cookies.length"
          type="button"
          role="tab"
          class="p-detail__segment"
          :class="{ 'is-active': activeView === 'cookies' }"
          :aria-selected="activeView === 'cookies'"
          @click="view = 'cookies'"
        >
          Cookies <em>{{ cookies.length }}</em>
        </button>
      </div>

      <button
        type="button"
        class="p-detail__layout"
        :class="{ 'is-on': split }"
        :aria-pressed="split"
        :title="split ? 'Show one at a time' : 'Show request and response together'"
        @click="split = !split"
      >
        <PIcon name="sidebar" :size="14" />
        Split
      </button>
    </div>

    <div v-if="!flow" class="p-detail__loading">
      <div v-for="line in 7" :key="line" class="phantom-skeleton p-detail__bone" :style="{ width: `${92 - line * 8}%` }" />
    </div>

    <div v-else-if="activeView === 'cookies'" class="p-detail__cookies">
      <div class="p-detail__crow is-head">
        <span>Name</span><span>Value</span><span>Domain</span><span>Flags</span>
      </div>
      <div v-for="(cookie, index) in cookies" :key="index" class="p-detail__crow">
        <span class="is-name" :title="cookie.name">{{ cookie.name }}</span>
        <span :title="cookie.value">{{ cookie.value }}</span>
        <span :title="cookie.domain">{{ cookie.domain }}</span>
        <span :title="cookie.flags">{{ cookie.flags }}</span>
      </div>
    </div>

    <div
      v-else
      ref="stack"
      class="p-detail__stack"
      :class="{ 'is-split': split, 'is-resizing': resizing }"
      :style="split ? { gridTemplateRows: `minmax(0, ${ratio}fr) 10px minmax(0, ${1 - ratio}fr)` } : undefined"
    >
      <section v-if="showRequest" class="p-detail__card">
        <PMessageView label="Request" :head="requestHead(flow)" :body="flow.request_body" :download-url="bodyUrl('request')" />
      </section>

      <div
        v-if="split"
        class="p-detail__divider"
        role="separator"
        aria-orientation="horizontal"
        aria-label="Resize request and response"
        tabindex="0"
        @pointerdown="onDividerDown"
        @dblclick="ratio = 0.45"
        @keydown="onDividerKey"
      />

      <section v-if="showResponse" class="p-detail__card">
        <div v-if="flow.error" class="p-detail__error">
          <PIcon name="close" :size="13" />
          Request failed: {{ flow.error }}
        </div>

        <PMessageView
          v-else
          label="Response"
          :head="responseHead(flow)"
          :body="flow.response_body"
          :mime="flow.mime_type"
          :download-url="bodyUrl('response')"
          empty-text="No response was recorded"
        />
      </section>
    </div>
  </aside>
</template>

<style scoped>
.p-detail {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-detail__head {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px 16px 12px 18px;
}

.p-detail__url {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding-right: 32px;
  font-family: var(--font-mono);
  font-size: 13px;
  color: var(--fg);
  white-space: nowrap;
  overflow: hidden;
}

.p-detail__host {
  color: var(--fg-subtle);
}

.p-detail__path {
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-detail__meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: var(--fg-subtle);
  font-variant-numeric: tabular-nums;
}

.p-detail__badge {
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 7px;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.06);
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.p-detail__badge.is-held {
  font-family: var(--font-sans);
  color: var(--accent);
  background: var(--accent-soft);
}

.p-detail__badge.is-err {
  color: var(--err);
  background: var(--sev-critical-bg);
}

.p-detail__actions {
  display: flex;
  gap: 6px;
}

.p-detail__switch {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 12px 12px 18px;
}

.p-detail__segments {
  display: flex;
  gap: 2px;
  padding: 3px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-detail__segment {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 12px;
  border-radius: 7px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.p-detail__segment:hover {
  color: var(--fg-muted);
}

.p-detail__segment.is-active {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow:
    0 0 0 1px var(--line-strong),
    0 1px 2px rgba(0, 0, 0, 0.4);
}

.p-detail__segment .tok-status {
  font-family: var(--font-mono);
  font-size: 11px;
}

.p-detail__segment em {
  font-style: normal;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-detail__layout {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px;
  margin-left: auto;
  border-radius: var(--r-2);
  font-size: 12px;
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-detail__layout:hover {
  color: var(--fg-muted);
  background: var(--hover);
}

.p-detail__layout.is-on {
  color: var(--fg);
  background: var(--active);
}

.p-detail__stack {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-rows: minmax(0, 1fr);
  padding: 0 10px 10px;
}

.p-detail__card {
  min-height: 0;
  display: flex;
  flex-direction: column;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: hidden;
}

.p-detail__divider {
  position: relative;
  cursor: row-resize;
  outline: none;
}

.p-detail__divider::after {
  content: '';
  position: absolute;
  left: 50%;
  top: 50%;
  width: 36px;
  height: 4px;
  translate: -50% -50%;
  border-radius: 2px;
  background: var(--line-strong);
  transition:
    background-color var(--dur-fast) var(--ease),
    width var(--dur) var(--ease-out);
}

.p-detail__divider:hover::after,
.p-detail__divider:focus-visible::after,
.is-resizing .p-detail__divider::after {
  width: 56px;
  background: var(--accent);
}

.p-detail__error {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 16px;
  font-size: 12.5px;
  color: var(--err);
}

.p-detail__loading {
  display: grid;
  gap: 10px;
  padding: 8px 18px;
}

.p-detail__bone {
  height: 12px;
}

.p-detail__cookies {
  flex: 1;
  min-height: 0;
  overflow: auto;
  margin: 0 10px 10px;
  padding: 6px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-detail__crow {
  display: grid;
  grid-template-columns: 1fr 1.4fr 1fr 0.8fr;
  gap: 10px;
  padding: 7px 8px;
  border-radius: var(--r-1);
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-muted);
}

.p-detail__crow:not(.is-head):hover {
  background: var(--hover);
}

.p-detail__crow.is-head {
  font-family: var(--font-sans);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-detail__crow span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-detail__crow .is-name {
  color: var(--fg);
}
</style>

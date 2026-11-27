<script setup lang="ts">
/**
 * Intercept: hold requests and responses in flight, edit them, then
 * forward or drop each one.
 *
 * The toolbar carries the interception switch (independent of starting
 * and stopping the proxy) and what to hold. The queue lists held items
 * oldest first with the time left before the backend forwards them
 * unchanged; the editor is the shared message editor. Ctrl/⌘+Enter
 * forwards, Ctrl/⌘+Backspace drops, and ↑/↓ walk the queue.
 */

import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import PButton from '../atoms/PButton.vue'
import PIcon from '../atoms/PIcon.vue'
import PResizeHandle from '../atoms/PResizeHandle.vue'
import PInterceptRules from './PInterceptRules.vue'
import PMessageView from './PMessageView.vue'
import { useResizable } from '@/composables/useResizable'
import { bodyInEditor, buildEdit, useInterceptStore } from '@/stores/intercept'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import type { InterceptItemSummary } from '@/api/types'
import { formatBytes } from '@/utils/format'
import { maskUrl } from '@/utils/secrets'

const intercept = useInterceptStore()
const proxy = useProxyStore()
const ui = useUiStore()

const rulesOpen = ref<boolean>(false)

const queuePanel = useResizable('intercept-queue', { initial: 340, min: 260, max: 560 })

const now = ref<Date>(new Date())

let clock: number | undefined

const detail = computed(() => (intercept.detail?.id === intercept.selectedId ? intercept.detail : null))

const draft = computed<string>({
  get: () => (detail.value ? intercept.draftOf(detail.value) : ''),
  set: (value) => {
    if (detail.value) {
      intercept.setDraft(detail.value.id, value)
    }
  },
})

const check = computed(() => (detail.value ? buildEdit(detail.value, draft.value) : { edit: null, error: null }))

const busy = computed<boolean>(() => Boolean(detail.value && intercept.busy.has(detail.value.id)))

const holding = computed<string>(() => {
  const options = intercept.options

  if (!options) return ''

  const kinds = [options.requests && 'requests', options.responses && 'responses'].filter(Boolean).join(' and ')
  const scope = options.in_scope_only ? 'in-scope ' : ''

  return kinds ? `Holding ${scope}${kinds}` : 'Nothing selected to hold'
})

function remaining(item: InterceptItemSummary): string {
  const seconds = Math.max(0, Math.round((new Date(item.expires_at).getTime() - now.value.getTime()) / 1000))

  return seconds >= 60 ? `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}` : `${seconds}s`
}

function urgency(item: InterceptItemSummary): boolean {
  return new Date(item.expires_at).getTime() - now.value.getTime() < 30_000
}

function pathOf(url: string): string {
  try {
    const parsed = new URL(url)

    return `${parsed.pathname}${parsed.search}`
  } catch {
    return url
  }
}

async function toggle(key: 'enabled' | 'requests' | 'responses' | 'in_scope_only'): Promise<void> {
  if (!intercept.options) {
    return
  }

  try {
    await intercept.setOptions({ [key]: !intercept.options[key] })
  } catch (error) {
    ui.fail(error)
  }
}

async function forward(): Promise<void> {
  if (!detail.value || busy.value) {
    return
  }

  try {
    const edited = await intercept.forward(detail.value, draft.value)

    ui.notify(edited ? 'Forwarded with your edits' : 'Forwarded')
  } catch (error) {
    ui.fail(error)
  }
}

async function drop(): Promise<void> {
  if (!detail.value || busy.value) {
    return
  }

  try {
    await intercept.drop(detail.value.id)
    ui.notify('Dropped')
  } catch (error) {
    ui.fail(error)
  }
}

async function releaseAll(): Promise<void> {
  try {
    const released = await intercept.releaseAll()

    ui.notify(`Forwarded ${released} held ${released === 1 ? 'item' : 'items'}`)
  } catch (error) {
    ui.fail(error)
  }
}

function move(step: number): void {
  const index = intercept.held.findIndex((item) => item.id === intercept.selectedId)
  const next = intercept.held[Math.min(intercept.held.length - 1, Math.max(0, index + step))]

  if (next) {
    void intercept.select(next.id)
  }
}

function onKeydown(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null
  const typing = Boolean(target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)))
  const mod = event.ctrlKey || event.metaKey

  if (mod && event.key === 'Enter') {
    event.preventDefault()
    void forward()
  } else if (mod && event.key === 'Backspace') {
    event.preventDefault()
    void drop()
  } else if (!typing && (event.key === 'ArrowDown' || event.key === 'ArrowUp')) {
    event.preventDefault()
    move(event.key === 'ArrowDown' ? 1 : -1)
  }
}

onMounted(() => {
  void intercept.load()
  window.addEventListener('keydown', onKeydown)
  clock = window.setInterval(() => (now.value = new Date()), 1000)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.clearInterval(clock)
})
</script>

<template>
  <div class="p-intercept">
    <div class="p-intercept__toolbar">
      <button
        type="button"
        class="p-intercept__switch"
        :class="{ 'is-on': intercept.enabled }"
        role="switch"
        :aria-checked="intercept.enabled"
        :disabled="!intercept.options"
        @click="toggle('enabled')"
      >
        <span class="p-intercept__track"><span class="p-intercept__thumb" /></span>
        Intercept {{ intercept.enabled ? 'on' : 'off' }}
      </button>

      <div class="p-intercept__chips" role="group" aria-label="What to hold">
        <button
          v-for="option in [
            { key: 'requests' as const, label: 'Requests' },
            { key: 'responses' as const, label: 'Responses' },
            { key: 'in_scope_only' as const, label: 'In scope only' },
          ]"
          :key="option.key"
          type="button"
          class="p-intercept__chip"
          :class="{ 'is-on': intercept.options?.[option.key] }"
          :aria-pressed="Boolean(intercept.options?.[option.key])"
          :disabled="!intercept.options"
          @click="toggle(option.key)"
        >
          <PIcon v-if="intercept.options?.[option.key]" name="check" :size="12" />
          {{ option.label }}
        </button>
      </div>

      <button type="button" class="p-intercept__chip" :disabled="!intercept.options" @click="rulesOpen = true">
        <PIcon name="filter" :size="12" />
        Rules
        <span v-if="intercept.options?.rules?.filter((rule) => rule.enabled).length" class="p-intercept__rules-count">
          {{ intercept.options?.rules?.filter((rule) => rule.enabled).length }}
        </span>
      </button>

      <span class="p-intercept__spacer" />

      <span v-if="!proxy.capturingHere && intercept.enabled" class="p-intercept__warn">Start capture to hold traffic</span>

      <PButton v-if="intercept.held.length" variant="secondary" @click="releaseAll">
        Forward all <span class="p-intercept__count">{{ intercept.held.length }}</span>
      </PButton>
    </div>

    <PInterceptRules v-model:open="rulesOpen" />

    <div v-if="intercept.loadError" class="p-intercept__empty">
      <p>{{ intercept.loadError }}</p>
      <PButton variant="ghost" @click="intercept.load()">Try again</PButton>
    </div>

    <div v-else-if="!intercept.held.length" class="p-intercept__empty">
      <div class="p-intercept__beacon" :class="{ 'is-on': intercept.enabled }">
        <PIcon :name="intercept.enabled ? 'pause' : 'play'" :size="20" />
      </div>

      <h2>{{ intercept.enabled ? 'Waiting for traffic' : 'Intercept is off' }}</h2>

      <p v-if="intercept.enabled">
        {{ holding }}. Each one stops here until you forward or drop it, or for
        {{ Math.round((intercept.options?.timeout ?? 300) / 60) }} minutes, after which it continues unchanged.
      </p>
      <p v-else>
        Traffic flows straight through. Turn intercept on to stop requests or responses mid-flight
        and edit them before they continue. Capture keeps running either way.
      </p>

      <PButton v-if="!intercept.enabled" variant="accent" :disabled="!intercept.options" @click="toggle('enabled')">
        Turn intercept on
      </PButton>
    </div>

    <div v-else class="p-intercept__body">
      <aside
        class="p-intercept__queue"
        :class="{ 'is-dragging': queuePanel.dragging.value }"
        :style="{ width: `${queuePanel.width.value}px` }"
      >
        <div class="p-intercept__queue-head">
          Held <span>{{ intercept.held.length }}</span>
        </div>

        <TransitionGroup name="p-intercept__row" tag="div" class="p-intercept__rows">
          <button
            v-for="item in intercept.held"
            :key="item.id"
            type="button"
            class="p-intercept__row"
            :class="{ 'is-active': item.id === intercept.selectedId }"
            @click="intercept.select(item.id)"
          >
            <span class="p-intercept__dir" :class="`is-${item.direction}`">
              {{ item.direction === 'request' ? 'REQ' : 'RES' }}
            </span>

            <span class="p-intercept__row-main">
              <span class="p-intercept__row-top">
                <span class="tok-method" :class="`tok-method-${item.method.toLowerCase()}`">{{ item.method }}</span>
                <span v-if="item.status_code" class="tok-status" :class="`tok-status-${String(item.status_code)[0]}`">{{ item.status_code }}</span>
                <span class="p-intercept__host">{{ item.host }}</span>
              </span>
              <span class="p-intercept__path">{{ maskUrl(pathOf(item.url)) }}</span>
            </span>

            <span class="p-intercept__timer" :class="{ 'is-urgent': urgency(item) }">{{ remaining(item) }}</span>
          </button>
        </TransitionGroup>

        <PResizeHandle :panel="queuePanel" edge="end" label="Resize held queue" />
      </aside>

      <section class="p-intercept__editor">
        <div v-if="!detail" class="p-intercept__loading">
          <div v-for="line in 8" :key="line" class="phantom-skeleton" :style="{ width: `${90 - line * 7}%` }" />
        </div>

        <template v-else>
          <header class="p-intercept__head">
            <div class="p-intercept__title">
              <span class="p-intercept__dir" :class="`is-${detail.direction}`">
                {{ detail.direction === 'request' ? 'Request' : 'Response' }}
              </span>
              <span class="p-intercept__url">{{ maskUrl(detail.url) }}</span>
            </div>

            <div class="p-intercept__actions">
              <span v-if="check.error" class="p-intercept__error">{{ check.error }}</span>
              <span v-else-if="check.edit" class="p-intercept__edited">Edited</span>

              <PButton variant="ghost" :disabled="busy" @click="drop">
                Drop <kbd>Ctrl ⌫</kbd>
              </PButton>
              <PButton variant="accent" :disabled="busy || Boolean(check.error)" @click="forward">
                <template #icon><PIcon name="arrow-right" :size="12" /></template>
                Forward <kbd>Ctrl ↵</kbd>
              </PButton>
            </div>
          </header>

          <p v-if="!bodyInEditor(detail) && detail.body_size" class="p-intercept__note">
            The {{ formatBytes(detail.body_size) }} body is
            {{ detail.body_editable ? 'binary' : 'larger than the capture limit' }} and is forwarded unchanged;
            the start line and headers can still be edited.
          </p>

          <div class="p-intercept__card">
            <PMessageView v-model="draft" editable :label="detail.direction === 'request' ? 'Edit request' : 'Edit response'" />
          </div>
        </template>
      </section>
    </div>
  </div>
</template>

<style scoped>
.p-intercept {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-intercept__toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 56px;
  flex-shrink: 0;
  padding: 0 14px 0 16px;
  border-bottom: 1px solid var(--line);
}

.p-intercept__switch {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 34px;
  padding: 0 14px 0 8px;
  border-radius: var(--r-full);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 13px;
  font-weight: 500;
  color: var(--fg-muted);
  transition:
    background-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease),
    color var(--dur) var(--ease);
}

.p-intercept__switch.is-on {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
  color: var(--fg);
}

.p-intercept__track {
  position: relative;
  width: 32px;
  height: 18px;
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.12);
  transition: background-color var(--dur) var(--ease);
}

.is-on .p-intercept__track {
  background: var(--accent);
}

.p-intercept__thumb {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.4);
  transition: transform 260ms cubic-bezier(0.34, 1.4, 0.64, 1);
}

.is-on .p-intercept__thumb {
  transform: translateX(14px);
}

.p-intercept__chips {
  display: flex;
  gap: 6px;
}

.p-intercept__chip {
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
    box-shadow var(--dur) var(--ease),
    color var(--dur) var(--ease);
}

.p-intercept__chip:hover:not(:disabled) {
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg-muted);
}

.p-intercept__chip.is-on {
  background: var(--active);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg);
}

.p-intercept__rules-count {
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: var(--accent-soft);
  font-size: 11px;
  font-weight: 600;
  color: var(--accent);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.p-intercept__spacer {
  flex: 1;
}

.p-intercept__warn {
  font-size: 12.5px;
  color: var(--warn);
}

.p-intercept__count {
  min-width: 20px;
  height: 18px;
  padding: 0 6px;
  border-radius: 9px;
  background: var(--accent);
  font-size: 11px;
  font-weight: 600;
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.p-intercept__empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 40px;
  text-align: center;
}

.p-intercept__empty h2 {
  margin: 6px 0 0;
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 600;
}

.p-intercept__empty p {
  max-width: 440px;
  margin: 0 0 8px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--fg-subtle);
  text-wrap: pretty;
}

.p-intercept__beacon {
  position: relative;
  width: 56px;
  height: 56px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-subtle);
}

.p-intercept__beacon.is-on {
  color: var(--accent);
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
}

.p-intercept__beacon.is-on::after {
  content: '';
  position: absolute;
  inset: -6px;
  border-radius: 50%;
  border: 1px solid var(--accent);
  animation: p-intercept-ping 2.4s var(--ease-out) infinite;
}

.p-intercept__body {
  flex: 1;
  min-height: 0;
  display: flex;
}

.p-intercept__queue {
  position: relative;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
  border-right: 1px solid var(--line);
  transition: width 320ms var(--ease-out);
}

.p-intercept__queue.is-dragging {
  transition: none;
}

.p-intercept__queue-head {
  display: flex;
  justify-content: space-between;
  padding: 14px 16px 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-intercept__rows {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0 8px 8px;
}

.p-intercept__row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: var(--r-3);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.p-intercept__row:hover {
  background: var(--hover);
}

.p-intercept__row.is-active {
  background: var(--surface-3);
  box-shadow:
    0 0 0 1px var(--line-strong),
    0 2px 6px rgba(0, 0, 0, 0.35);
}

.p-intercept__dir {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 6px;
  border-radius: 6px;
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.p-intercept__dir.is-request {
  color: var(--accent);
  background: var(--accent-soft);
}

.p-intercept__dir.is-response {
  color: var(--sev-info);
  background: var(--sev-info-bg);
}

.p-intercept__row-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.p-intercept__row-top {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 11px;
}

.p-intercept__host {
  font-family: var(--font-sans);
  font-size: 12.5px;
  color: var(--fg-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-intercept__path {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-intercept__timer {
  flex-shrink: 0;
  font-size: 11.5px;
  color: var(--fg-faint);
  font-variant-numeric: tabular-nums;
}

.p-intercept__timer.is-urgent {
  color: var(--warn);
}

.p-intercept__editor {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-intercept__head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px 12px 16px;
}

.p-intercept__title {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.p-intercept__url {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-intercept__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-intercept__actions kbd {
  margin-left: 4px;
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.08);
  font-family: var(--font-sans);
  font-size: 10.5px;
}

.p-intercept__edited {
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--sev-medium-bg);
  font-size: 11.5px;
  color: var(--warn);
}

.p-intercept__error {
  max-width: 260px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12px;
  color: var(--err);
}

.p-intercept__note {
  margin: 0 14px 10px 16px;
  padding: 10px 12px;
  border-radius: var(--r-2);
  background: var(--surface-2);
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-intercept__card {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  margin: 0 12px 12px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: hidden;
}

.p-intercept__loading {
  display: grid;
  gap: 10px;
  padding: 20px 16px;
}

.p-intercept__loading > * {
  height: 12px;
}

.p-intercept__row-enter-active {
  transition:
    opacity 220ms var(--ease-out),
    transform 280ms var(--ease-out);
}

.p-intercept__row-leave-active {
  transition:
    opacity 160ms var(--ease),
    transform 160ms var(--ease);
}

.p-intercept__row-enter-from {
  opacity: 0;
  transform: translateY(-6px);
}

.p-intercept__row-leave-to {
  opacity: 0;
  transform: translateX(-12px);
}

.p-intercept__row-move {
  transition: transform 240ms var(--ease-out);
}

@keyframes p-intercept-ping {
  0% {
    transform: scale(0.85);
    opacity: 0.7;
  }

  100% {
    transform: scale(1.35);
    opacity: 0;
  }
}
</style>

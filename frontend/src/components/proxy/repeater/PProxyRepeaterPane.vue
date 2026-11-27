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
import PIcon from '@/components/atoms/PIcon.vue'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PSplitDivider from '@/components/atoms/PSplitDivider.vue'
import PRepeaterTabs from './PRepeaterTabs.vue'
import PRepeaterRequestCard from './PRepeaterRequestCard.vue'
import PRepeaterResponseCard from './PRepeaterResponseCard.vue'
import { useRepeaterTabs } from '@/composables/useRepeaterTabs'
import { useIntruderStore } from '@/stores/intruder'
import { escapeTemplate } from '@/utils/intruder'

const { tabs, activeId, renamingId, active, parsed, count, addTab, closeTab, startRename, finishRename, open, send } = useRepeaterTabs()

const ratio = useLocalStorage<number>('phantom.repeater.ratio', 0.5)

const intruder = useIntruderStore()

/**
 * Start an Intruder draft from the open tab: its raw request, escaped, to
 * the endpoint the tab resolves to.
 */
function toIntruder(): void {
  const input = parsed.value.input

  if (!active.value || !input) {
    return
  }

  const url = new URL(input.url)

  void intruder.fromTemplate({
    name:     `${input.method} ${url.host}${url.pathname}`,
    scheme:   url.protocol === 'http:' ? 'http' : 'https',
    host:     url.hostname,
    port:     Number(url.port) || (url.protocol === 'http:' ? 80 : 443),
    template: escapeTemplate(active.value.raw),
  })
}

/**
 * Open a raw request (from the Decoder) in a new tab.
 */
function openRaw(raw: string): void {
  addTab(raw)
}

defineExpose({ open, openRaw, count })
</script>

<template>
  <div class="p-repeater">
    <div class="p-repeater__bar">
      <PRepeaterTabs
        :tabs="tabs"
        :active-id="activeId"
        :renaming-id="renamingId"
        @select="activeId = $event"
        @rename="startRename"
        @finish-rename="finishRename"
        @cancel-rename="renamingId = null"
        @close="closeTab"
      />

      <button type="button" class="p-repeater__add" aria-label="New request" title="New request" @click="addTab()">
        <PIcon name="plus" :size="14" />
      </button>

      <span class="p-repeater__spacer" />

      <PButton v-if="active" variant="ghost" :disabled="!parsed.input" title="Send to Intruder" @click="toIntruder">
        <template #icon><PIcon name="crosshair" :size="12" /></template>
        Intruder
      </PButton>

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

    <div v-else class="p-repeater__split" :style="{ gridTemplateColumns: `minmax(0, ${ratio}fr) 10px minmax(0, ${1 - ratio}fr)` }">
      <PRepeaterRequestCard v-model="active.raw" class="p-repeater__card" :error="parsed.error" :note="active.note" @send="send" />

      <PSplitDivider v-model="ratio" orientation="vertical" :min="0.25" :max="0.75" :reset="0.5" label="Resize request and response" />

      <PRepeaterResponseCard class="p-repeater__card" :tab="active" />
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

.p-repeater__empty {
  flex: 1;
  display: flex;
}

.p-repeater__empty > * {
  flex: 1;
}
</style>

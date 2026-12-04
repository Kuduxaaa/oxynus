<script setup lang="ts">
/**
 * Summary on top of the exchange detail: method and URL, status, timing,
 * size and how the request was made, with the actions that reuse it
 * (Repeater, Intruder, Replay, copy as cURL with secrets redacted, attach
 * to the agent conversation), and
 * delete, confirmed in place like every delete in the history.
 * `inline` lays it out as one row across the width, for the detail
 * below the table; the URL then takes the room left by the actions.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PButton from '@/components/atoms/PButton.vue'
import { useAttachToAgent } from '@/composables/useAttachToAgent'
import { useFlowDeleteStore } from '@/stores/flowDelete'
import { useIntruderStore } from '@/stores/intruder'
import { useUiStore } from '@/stores/ui'
import { formatBytes } from '@/utils/format'
import { curlCommand } from '@/utils/httpMessage'
import type { FlowDetail } from '@/api/types'
import type { ProxyEntry } from '@/types'
import { maskText, maskUrl } from '@/utils/secrets'

interface Props {
  request: ProxyEntry
  flow:    FlowDetail | null
  inline?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  inline: false,
})

const emit = defineEmits<{ repeat: [send: boolean] }>()

const ui = useUiStore()
const intruder = useIntruderStore()
const flowDelete = useFlowDeleteStore()
const agent = useAttachToAgent()

const statusClass = computed<string>(() => `tok-status-${String(props.request.status)[0] ?? '0'}`)

/**
 * Copy the exchange as a cURL command with its secrets masked.
 */
async function copyCurl(): Promise<void> {
  if (!props.flow) {
    return
  }

  const { command, binary } = curlCommand(props.flow)
  const text = maskText(command)
  const notes = [binary && 'binary body left out', text !== command && 'secrets redacted; right-click the request to copy them'].filter(Boolean)

  try {
    await navigator.clipboard.writeText(text)
    ui.notify(notes.length ? `Copied cURL command (${notes.join(', ')})` : 'Copied cURL command')
  } catch (error) {
    ui.fail(error)
  }
}
</script>

<template>
  <header class="p-detail__head" :class="{ 'is-inline': inline }">
    <div class="p-detail__url" :title="maskUrl(`${request.scheme}://${request.host}${request.path}`)">
      <span class="tok-method" :class="`tok-method-${request.method.toLowerCase()}`">{{ request.method }}</span>
      <span class="p-detail__host">{{ request.host }}</span><span class="p-detail__path">{{ maskUrl(request.path) }}</span>
    </div>

    <div class="p-detail__meta">
      <span v-if="request.error" class="p-detail__badge is-err">Failed</span>
      <span v-else-if="request.status" class="p-detail__badge tok-status" :class="statusClass">{{ request.status }}</span>
      <span>{{ request.dur }} ms</span>
      <span>{{ formatBytes(request.size) }}</span>
      <span v-if="request.source === 'replay' || request.source === 'intruder' || request.source === 'scan'" class="p-detail__badge">{{ request.source === 'replay' ? 'Replay' : request.source === 'intruder' ? 'Intruder' : 'Scan' }}</span>
      <span v-if="request.intercepted" class="p-detail__badge is-held">{{ request.edited ? 'Intercepted · edited' : 'Intercepted' }}</span>
    </div>

    <div class="p-detail__actions">
      <PButton size="sm" variant="secondary" :disabled="!flow" @click="emit('repeat', false)">
        <template #icon><PIcon name="arrow-right" :size="12" /></template>Repeater
      </PButton>
      <PButton size="sm" variant="ghost" :disabled="!flow || flow.kind === 'websocket'" @click="flow && intruder.fromFlow(flow.id)">
        <template #icon><PIcon name="crosshair" :size="12" /></template>Intruder
      </PButton>
      <PButton size="sm" variant="ghost" :disabled="!flow" @click="emit('repeat', true)">
        <template #icon><PIcon name="refresh" :size="12" /></template>Replay
      </PButton>
      <PButton size="sm" variant="ghost" :disabled="!flow" @click="copyCurl">
        <template #icon><PIcon name="copy" :size="12" /></template>cURL
      </PButton>
      <PButton size="sm" variant="ghost" title="Attach this request to the agent conversation" @click="agent.attach([{ kind: 'flow', id: request.id, label: `${request.method} ${request.host}${request.path}`.slice(0, 120) }])">
        <template #icon><PIcon name="agent" :size="12" /></template>Ask agent
      </PButton>
      <button type="button" class="p-detail__delete" title="Delete this request" aria-label="Delete this request" @click="flowDelete.ask([request.id])">
        <PIcon name="trash" :size="13" />
      </button>
    </div>
  </header>
</template>

<style scoped>
.p-detail__head {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px 16px 12px 18px;
}

.p-detail__head.is-inline {
  flex-direction: row;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
  padding: 10px 52px 8px 16px;
}

.p-detail__head.is-inline .p-detail__url {
  flex: 1 1 240px;
  min-width: 240px;
  padding-right: 0;
}

.p-detail__head.is-inline .p-detail__meta,
.p-detail__head.is-inline .p-detail__actions {
  flex-shrink: 0;
}

.p-detail__head.is-inline .p-detail__delete {
  margin-left: 4px;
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
  background: var(--fill-2);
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
  flex-wrap: wrap;
  gap: 6px;
}

.p-detail__delete {
  width: 28px;
  height: 28px;
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-2);
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-detail__delete:hover {
  color: var(--err);
  background: color-mix(in srgb, var(--err) 10%, transparent);
}
</style>

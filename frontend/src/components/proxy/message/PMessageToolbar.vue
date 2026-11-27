<script setup lang="ts">
/**
 * Toolbar of the message viewer: label, mode tabs, size and content type,
 * the secrets reveal toggle, line wrapping, download and copy.
 *
 * Mode tabs are only shown when there is more than one mode to choose.
 * `mode`, `reveal` and `wrap` are bound with `v-model`; copy is emitted so
 * the viewer decides what the current mode shows.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import { MODE_LABELS, type MessageMode } from '@/composables/useMessageContent'

interface Props {
  label:       string
  modes:       MessageMode[]
  truncated:   boolean
  sizeLabel:   string
  contentType: string
  secrets:     number
  downloadUrl: string | null
}

defineProps<Props>()

const emit = defineEmits<{ copy: [] }>()

const mode = defineModel<MessageMode>('mode', { required: true })
const reveal = defineModel<boolean>('reveal', { required: true })
const wrap = defineModel<boolean>('wrap', { required: true })
</script>

<template>
  <header class="p-message__bar">
    <span v-if="label" class="p-message__label">{{ label }}</span>

    <div v-if="modes.length > 1" class="p-message__modes" role="tablist">
      <button
        v-for="item in modes"
        :key="item"
        type="button"
        role="tab"
        class="p-message__mode"
        :class="{ 'is-active': mode === item }"
        :aria-selected="mode === item"
        @click="mode = item"
      >
        {{ MODE_LABELS[item] }}
      </button>
    </div>

    <span class="p-message__spacer" />

    <span v-if="truncated" class="p-message__flag">truncated</span>
    <span v-if="sizeLabel" class="p-message__meta">{{ sizeLabel }}</span>
    <span v-if="contentType" class="p-message__meta">{{ contentType }}</span>

    <button
      v-if="secrets"
      type="button"
      class="p-message__tool p-message__secrets"
      :class="{ 'is-revealed': reveal }"
      :aria-pressed="reveal"
      :title="reveal ? 'Hide secrets again' : 'Show the masked secrets in this view'"
      @click="reveal = !reveal"
    >
      <PIcon name="eye" :size="13" />
      {{ reveal ? 'Secrets shown' : `${secrets} hidden` }}
    </button>

    <button type="button" class="p-message__tool" :class="{ 'is-on': wrap }" :aria-pressed="wrap" @click="wrap = !wrap">
      Wrap
    </button>

    <a
      v-if="downloadUrl"
      class="p-message__tool"
      :href="downloadUrl"
      download
      aria-label="Download the captured bytes"
      title="Download the captured bytes"
    >
      <PIcon name="external" :size="13" />
    </a>

    <button type="button" class="p-message__tool" aria-label="Copy" @click="emit('copy')">
      <PIcon name="copy" :size="13" />
    </button>
  </header>
</template>

<style scoped>
.p-message__bar {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 40px;
  flex-shrink: 0;
  padding: 0 8px 0 12px;
  border-bottom: 1px solid var(--line);
}

.p-message__label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--fg);
  margin-right: 4px;
}

.p-message__modes {
  display: flex;
  gap: 2px;
  padding: 2px;
  border-radius: var(--r-2);
  background: var(--surface-2);
}

.p-message__mode {
  height: 24px;
  padding: 0 9px;
  border-radius: 6px;
  font-size: 12px;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-message__mode:hover {
  color: var(--fg-muted);
}

.p-message__mode.is-active {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow: 0 0 0 1px var(--line);
}

.p-message__spacer {
  flex: 1;
}

.p-message__meta {
  font-size: 11.5px;
  color: var(--fg-faint);
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.p-message__flag {
  font-size: 11px;
  color: var(--warn);
  padding: 1px 6px;
  border-radius: 5px;
  background: var(--sev-medium-bg);
}

.p-message__tool {
  height: 26px;
  min-width: 26px;
  padding: 0 7px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  font-size: 12px;
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-message__tool:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-message__tool.is-on {
  color: var(--fg-muted);
}

.p-message__secrets {
  gap: 5px;
  color: var(--fg-subtle);
}

.p-message__secrets.is-revealed {
  color: var(--warn);
  background: var(--sev-medium-bg);
}
</style>

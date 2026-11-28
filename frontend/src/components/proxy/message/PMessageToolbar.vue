<script setup lang="ts">
/**
 * Toolbar of the message viewer: label, mode tabs, the secrets reveal
 * toggle, find, fold all / unfold all, line numbers, line wrapping,
 * download and copy. Size and content type live in the metadata row.
 *
 * Mode tabs are only shown when there is more than one mode to choose.
 * `mode`, `reveal` and `wrap` are bound with `v-model`; copy is emitted so
 * the viewer decides what the current mode shows.
 *
 * When the tools would not fit on one row (`useToolbarFit`) the toolbar
 * turns compact: the secrets toggle and Wrap become icons, and line
 * numbers, the fold actions and the download move into a ⋯ menu.
 */

import { ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useToolbarFit } from '@/composables/useToolbarFit'
import { MODE_LABELS, type MessageMode } from '@/composables/useMessageContent'
import PMessageDownload from './PMessageDownload.vue'
import PMessageMoreMenu from './PMessageMoreMenu.vue'

interface Props {
  label:       string
  modes:       MessageMode[]
  secrets:     number
  downloadUrl: string | null
  findable:    boolean
  foldable:    boolean
  numbered:    boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ copy: []; find: []; foldAll: []; unfoldAll: [] }>()

const mode = defineModel<MessageMode>('mode', { required: true })
const reveal = defineModel<boolean>('reveal', { required: true })
const wrap = defineModel<boolean>('wrap', { required: true })
const numbers = defineModel<boolean>('numbers', { required: true })

const bar = ref<HTMLElement | null>(null)

const compact = useToolbarFit(bar, '.p-message__tools', () => [
  props.label,
  props.modes.join(),
  props.secrets > 0,
  props.findable,
  props.foldable,
  props.numbered,
  Boolean(props.downloadUrl),
  reveal.value,
].join('|'))
</script>

<template>
  <header ref="bar" class="p-message__bar" :class="{ 'is-compact': compact }">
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

    <div class="p-message__tools">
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
        <template v-if="compact">{{ reveal ? '' : secrets }}</template>
        <template v-else>{{ reveal ? 'Secrets shown' : `${secrets} hidden` }}</template>
      </button>

      <button v-if="findable" type="button" class="p-message__tool" aria-label="Find in message" title="Find (Ctrl+F)" @click="emit('find')">
        <PIcon name="search" :size="13" />
      </button>

      <template v-if="foldable && !compact">
        <button type="button" class="p-message__tool" aria-label="Fold all blocks" title="Fold all blocks" @click="emit('foldAll')">
          <PIcon name="chevron-right" :size="13" />
        </button>
        <button type="button" class="p-message__tool" aria-label="Unfold every block" title="Unfold every block" @click="emit('unfoldAll')">
          <PIcon name="chevron-down" :size="13" />
        </button>
      </template>

      <button v-if="numbered && !compact" type="button" class="p-message__tool" :class="{ 'is-on': numbers }" :aria-pressed="numbers" aria-label="Line numbers" title="Line numbers" @click="numbers = !numbers">
        #
      </button>

      <button type="button" class="p-message__tool" :class="{ 'is-on': wrap }" :aria-pressed="wrap" aria-label="Wrap long lines" title="Wrap long lines" @click="wrap = !wrap">
        <PIcon v-if="compact" name="wrap" :size="13" />
        <template v-else>Wrap</template>
      </button>

      <PMessageDownload v-if="downloadUrl && !compact" :url="downloadUrl" />

      <button type="button" class="p-message__tool" aria-label="Copy" @click="emit('copy')">
        <PIcon name="copy" :size="13" />
      </button>

      <PMessageMoreMenu
        v-if="compact"
        v-model:numbers="numbers"
        :foldable="foldable"
        :numbered="numbered"
        :download-url="downloadUrl"
        @fold-all="emit('foldAll')"
        @unfold-all="emit('unfoldAll')"
      />
    </div>
  </header>
</template>

<style scoped>
.p-message__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  min-height: 40px;
  flex-shrink: 0;
  padding: 6px 8px 6px 12px;
  border-bottom: 1px solid var(--line);
}

.p-message__tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 4px 8px;
  margin-left: auto;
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

.p-message__bar.is-compact {
  gap: 4px;
  padding: 6px 6px 6px 10px;
}

.p-message__bar.is-compact .p-message__tools {
  gap: 2px;
}

.p-message__bar.is-compact .p-message__label {
  margin-right: 0;
}

.p-message__bar.is-compact .p-message__mode {
  padding: 0 6px;
}

:deep(.p-message__tool) {
  flex-shrink: 0;
  white-space: nowrap;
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

:deep(.p-message__tool:hover) {
  color: var(--fg);
  background: var(--hover);
}

:deep(.p-message__tool.is-on) {
  color: var(--fg-muted);
}

.p-message__bar.is-compact :deep(.p-message__tool) {
  min-width: 24px;
  padding: 0 5px;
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

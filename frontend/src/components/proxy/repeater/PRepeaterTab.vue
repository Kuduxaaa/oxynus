<script setup lang="ts">
/**
 * One Repeater tab: status dot (spinning while sending), method, and the
 * custom name or the path. Double-click renames in place (Enter or blur
 * commits, Escape cancels); middle click or the hover × closes; the
 * right-click menu renames, duplicates or closes.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { ContextMenu, ContextMenuContent, ContextMenuItem, ContextMenuSeparator, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { TabSummary } from '@/api/repeaterTypes'
import { maskUrl } from '@/utils/secrets'
import { tabInfo, tabStatusClass } from '@/utils/repeater'

interface Props {
  tab:      TabSummary
  active:   boolean
  renaming: boolean
  sending:  boolean
  error:    string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  select:       []
  rename:       []
  finishRename: [value: string]
  cancelRename: []
  duplicate:    []
  close:        []
}>()

const info = computed(() => tabInfo(props.tab))
const status = computed<string>(() => tabStatusClass(props.tab.last_send, props.error))
const title = computed<string | undefined>(() => (info.value.host ? `${info.value.method} ${info.value.host}${maskUrl(info.value.path)}` : undefined))
</script>

<template>
  <ContextMenu>
    <ContextMenuTrigger as-child>
      <div
        class="p-repeater__tab"
        :class="{ 'is-active': active }"
        role="tab"
        :aria-selected="active"
        tabindex="0"
        :title="title"
        @click="emit('select')"
        @dblclick="emit('rename')"
        @auxclick.middle="emit('close')"
        @keydown.enter="emit('select')"
      >
        <span class="p-repeater__dot" :class="status">
          <span v-if="sending" class="p-repeater__spin" />
        </span>

        <span class="p-repeater__method tok-method" :class="`tok-method-${info.method.toLowerCase()}`">{{ info.method }}</span>

        <input
          v-if="renaming"
          class="p-repeater__rename"
          :data-rename="tab.id"
          :value="tab.name ?? info.path"
          aria-label="Tab name"
          @keydown.enter="emit('finishRename', ($event.target as HTMLInputElement).value)"
          @keydown.esc="emit('cancelRename')"
          @blur="emit('finishRename', ($event.target as HTMLInputElement).value)"
          @click.stop
        />
        <span v-else class="p-repeater__name">{{ tab.name ?? maskUrl(info.path) }}</span>

        <span v-if="tab.send_count" class="p-repeater__count" :title="`${tab.send_count} sends`">{{ tab.send_count }}</span>

        <button type="button" class="p-repeater__close" aria-label="Close tab" @click.stop="emit('close')">
          <PIcon name="close" :size="11" />
        </button>
      </div>
    </ContextMenuTrigger>

    <ContextMenuContent class="w-48">
      <ContextMenuItem @select="emit('rename')">Rename</ContextMenuItem>
      <ContextMenuItem @select="emit('duplicate')">Duplicate</ContextMenuItem>
      <ContextMenuSeparator class="bg-hair" />
      <ContextMenuItem @select="emit('close')">Close <span class="ml-auto text-[11px] opacity-60">Alt W</span></ContextMenuItem>
    </ContextMenuContent>
  </ContextMenu>
</template>

<style scoped>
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

.p-repeater__dot.is-2 { background: var(--ok); opacity: 1; }
.p-repeater__dot.is-3 { background: var(--fg-muted); opacity: 1; }
.p-repeater__dot.is-4 { background: var(--warn); opacity: 1; }
.p-repeater__dot.is-5,
.p-repeater__dot.is-err { background: var(--err); opacity: 1; }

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

.p-repeater__count {
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--fg-faint);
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
  position: relative;
}

.p-repeater__close::after {
  content: '';
  position: absolute;
  inset: -1px -1px;
}

.p-repeater__tab:hover .p-repeater__close,
.p-repeater__tab.is-active .p-repeater__close {
  opacity: 1;
}

.p-repeater__close:hover {
  color: var(--fg);
  background: var(--hover);
}

@keyframes p-repeater-spin {
  to {
    transform: rotate(360deg);
  }
}
</style>

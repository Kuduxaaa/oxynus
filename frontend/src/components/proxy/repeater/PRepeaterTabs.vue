<script setup lang="ts">
/**
 * Tab strip of the Repeater.
 *
 * Each tab shows a status dot (spinning while sending), the method and the
 * path or the custom name. Click selects, double-click renames, middle
 * click or the hover × closes. The rename field commits on Enter or blur
 * and cancels on Escape.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import { maskUrl } from '@/utils/secrets'
import { tabInfo as info, tabStatusClass as statusClass, type RepeaterTab } from '@/utils/repeater'

interface Props {
  tabs:       RepeaterTab[]
  activeId:   number | null
  renamingId: number | null
}

defineProps<Props>()

const emit = defineEmits<{
  select:       [id: number]
  rename:       [tab: RepeaterTab]
  finishRename: [tab: RepeaterTab, value: string]
  cancelRename: []
  close:        [id: number]
}>()
</script>

<template>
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
      @click="emit('select', tab.id)"
      @dblclick="emit('rename', tab)"
      @auxclick.middle="emit('close', tab.id)"
      @keydown.enter="emit('select', tab.id)"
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
        @keydown.enter="emit('finishRename', tab, ($event.target as HTMLInputElement).value)"
        @keydown.esc="emit('cancelRename')"
        @blur="emit('finishRename', tab, ($event.target as HTMLInputElement).value)"
        @click.stop
      />
      <span v-else class="p-repeater__name">{{ tab.name ?? maskUrl(info(tab).path) }}</span>

      <button type="button" class="p-repeater__close" aria-label="Close tab" @click.stop="emit('close', tab.id)">
        <PIcon name="close" :size="11" />
      </button>
    </div>
  </TransitionGroup>
</template>

<style scoped>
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

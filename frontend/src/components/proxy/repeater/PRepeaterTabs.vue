<script setup lang="ts">
/**
 * Tab strip of the Repeater. Tabs are dragged to reorder (the order is
 * saved on the backend); a thin accent line marks where a dragged tab
 * will land. Each tab handles its own rename, duplicate, close and
 * reopen-last-closed from its menu.
 */

import { ref } from 'vue'
import PRepeaterTab from './PRepeaterTab.vue'
import type { TabSummary } from '@/api/repeaterTypes'

interface Props {
  tabs:       TabSummary[]
  activeId:   number | null
  renamingId: number | null
  sending:    (id: number) => boolean
  error:      (id: number) => string | null
}

defineProps<Props>()

const emit = defineEmits<{
  select:       [id: number]
  rename:       [id: number]
  finishRename: [id: number, value: string]
  cancelRename: []
  duplicate:    [id: number]
  close:        [id: number]
  reopen:       []
  move:         [id: number, before: number | null]
}>()

const dragging = ref<number | null>(null)
const over = ref<number | null>(null)

function start(event: DragEvent, id: number): void {
  dragging.value = id
  event.dataTransfer?.setData('text/plain', String(id))

  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
  }
}

function drop(before: number | null): void {
  const id = dragging.value

  dragging.value = null
  over.value = null

  if (id !== null && id !== before) {
    emit('move', id, before)
  }
}
</script>

<template>
  <TransitionGroup
    name="p-repeater__tab"
    tag="div"
    class="p-repeater__tabs"
    role="tablist"
    aria-label="Repeater requests"
    @dragover.prevent
    @drop.prevent="drop(null)"
  >
    <div
      v-for="tab in tabs"
      :key="tab.id"
      class="p-repeater__slot"
      :class="{ 'is-dragging': dragging === tab.id, 'is-drop-target': over === tab.id && dragging !== tab.id }"
      :draggable="renamingId !== tab.id"
      @dragstart="start($event, tab.id)"
      @dragend="dragging = null; over = null"
      @dragover.prevent="over = tab.id"
      @drop.prevent.stop="drop(tab.id)"
    >
      <PRepeaterTab
        :tab="tab"
        :active="tab.id === activeId"
        :renaming="tab.id === renamingId"
        :sending="sending(tab.id)"
        :error="error(tab.id)"
        @select="emit('select', tab.id)"
        @rename="emit('rename', tab.id)"
        @finish-rename="(value: string) => emit('finishRename', tab.id, value)"
        @cancel-rename="emit('cancelRename')"
        @duplicate="emit('duplicate', tab.id)"
        @close="emit('close', tab.id)"
        @reopen="emit('reopen')"
      />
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

.p-repeater__slot {
  position: relative;
  display: flex;
  flex-shrink: 0;
}

.p-repeater__slot.is-dragging {
  opacity: 0.45;
}

.p-repeater__slot.is-drop-target::before {
  content: '';
  position: absolute;
  top: 6px;
  bottom: 6px;
  left: -3px;
  width: 2px;
  border-radius: 2px;
  background: var(--accent);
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
</style>

<script setup lang="ts">
/**
 * Saved history views in the proxy sidebar: pinned views right under the
 * traffic scopes, the others in their own group. Right-click a view to
 * rename it in place, pin or unpin it, or delete it (with an in-place
 * confirmation). Picking a view emits `pick` with its id.
 */

import { nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { SavedView } from '@/api/annotationTypes'
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuSeparator,
  ContextMenuTrigger,
} from '@/components/ui/context-menu'
import { useAnnotationsStore } from '@/stores/annotations'
import { useUiStore } from '@/stores/ui'
import { viewFilterCount } from '@/utils/historyQuery'

interface Props {
  views:  SavedView[]
  active: number | null
}

defineProps<Props>()

const emit = defineEmits<{
  pick:    [id: number]
  removed: [id: number]
}>()

const annotations = useAnnotationsStore()
const ui = useUiStore()

const renaming = ref<number | null>(null)
const confirming = ref<number | null>(null)
const draft = ref<string>('')
const field = ref<HTMLInputElement[]>([])

async function startRename(view: SavedView): Promise<void> {
  renaming.value = view.id
  draft.value = view.name
  await nextTick()
  field.value[0]?.select()
}

async function rename(view: SavedView): Promise<void> {
  const name = draft.value.trim()

  renaming.value = null

  if (name && name !== view.name) {
    await annotations.updateView(view.id, { name }).catch(ui.fail)
  }
}

function pin(view: SavedView): void {
  annotations.updateView(view.id, { pinned: !view.pinned }).catch(ui.fail)
}

async function remove(view: SavedView): Promise<void> {
  confirming.value = null

  try {
    await annotations.deleteView(view.id)
    ui.notify(`Deleted view ${view.name}`)
    emit('removed', view.id)
  } catch (error) {
    ui.fail(error)
  }
}
</script>

<template>
  <ContextMenu v-for="view in views" :key="view.id" :modal="false">
    <ContextMenuTrigger as-child>
      <div class="p-view" :class="{ 'is-active': active === view.id }">
        <form v-if="renaming === view.id" class="p-view__rename" @submit.prevent="rename(view)">
          <input ref="field" v-model="draft" maxlength="64" aria-label="View name" @blur="rename(view)" @keydown.esc="renaming = null" />
        </form>

        <div v-else-if="confirming === view.id" class="p-view__confirm">
          <span>Delete {{ view.name }}?</span>
          <button type="button" @click="confirming = null">Keep</button>
          <button type="button" class="is-danger" @click="remove(view)">Delete</button>
        </div>

        <button v-else type="button" class="p-view__item" :title="`${viewFilterCount(view.query)} ${viewFilterCount(view.query) === 1 ? 'filter' : 'filters'}`" @click="emit('pick', view.id)">
          <PIcon name="filter" :size="13" />
          <span class="p-view__name">{{ view.name }}</span>
          <PIcon v-if="view.pinned" name="dot" :size="10" class="p-view__pin" />
        </button>
      </div>
    </ContextMenuTrigger>

    <ContextMenuContent class="w-48">
      <ContextMenuItem @select="startRename(view)">Rename</ContextMenuItem>
      <ContextMenuItem @select="pin(view)">{{ view.pinned ? 'Unpin' : 'Pin to Traffic' }}</ContextMenuItem>
      <ContextMenuSeparator class="bg-hair" />
      <ContextMenuItem class="p-view__danger" @select="confirming = view.id">Delete view</ContextMenuItem>
    </ContextMenuContent>
  </ContextMenu>
</template>

<style scoped>
.p-view__item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  height: 32px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 13px;
  color: var(--fg-muted);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease), color var(--dur-fast) var(--ease);
}

.p-view__item svg {
  flex-shrink: 0;
  color: var(--fg-faint);
}

.p-view__item:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-view.is-active .p-view__item {
  background: var(--active);
  color: var(--fg);
}

.p-view__name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-view__pin {
  color: var(--accent);
}

.p-view__rename input {
  width: 100%;
  height: 32px;
  padding: 0 8px;
  border: 0;
  border-radius: var(--r-2);
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  font-size: 13px;
  color: var(--fg);
}

.p-view__confirm {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 4px 0 8px;
  font-size: 12px;
  color: var(--fg-muted);
  animation: p-view-in var(--dur) var(--ease-out);
}

.p-view__confirm span {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-view__confirm button {
  height: 24px;
  padding: 0 8px;
  border-radius: var(--r-1);
  font-size: 12px;
  color: var(--fg-muted);
}

.p-view__confirm button:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-view__confirm .is-danger {
  color: var(--err);
}

.p-view__danger {
  color: var(--err);
}

@keyframes p-view-in {
  from {
    opacity: 0;
  }
}
</style>

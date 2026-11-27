<script setup lang="ts">
/**
 * One folder in the notes sidebar. Click filters the list by it, the
 * chevron folds its subfolders, double click renames it in place. Notes
 * and folders dropped on it move into it. Its menu adds a subfolder,
 * renames, or deletes with an in-place confirmation (notes move up);
 * the same actions are on its right-click menu.
 */

import { nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { ContextMenu, ContextMenuContent, ContextMenuItem, ContextMenuSeparator, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { FolderNode } from '@/utils/notes/folders'

interface Props {
  node:      FolderNode
  active:    boolean
  collapsed: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{
  select:    []
  toggle:    []
  rename:    [name: string]
  remove:    []
  subfolder: []
  drop:      [payload: string]
}>()

const editing = ref<boolean>(false)
const confirming = ref<boolean>(false)
const over = ref<boolean>(false)
const draft = ref<string>('')
const input = ref<HTMLInputElement | null>(null)

async function startRename(): Promise<void> {
  draft.value = props.node.folder.name
  editing.value = true
  await nextTick()
  input.value?.select()
}

function finish(save: boolean): void {
  const name = draft.value.trim()

  editing.value = false

  if (save && name && name !== props.node.folder.name) {
    emit('rename', name)
  }
}

function onDrop(event: DragEvent): void {
  over.value = false

  const payload = event.dataTransfer?.getData('application/x-phantom-note') ?? ''

  if (payload) {
    emit('drop', payload)
  }
}
</script>

<template>
  <ContextMenu :modal="false">
    <ContextMenuTrigger as-child>
      <div
        class="p-folder-row"
        :class="{ 'is-active': active, 'is-over': over }"
        :style="{ paddingLeft: `${6 + node.depth * 14}px` }"
        @dragover.prevent="over = true"
        @dragleave="over = false"
        @drop.prevent="onDrop"
      >
        <button type="button" class="p-folder-row__chev" :class="{ 'is-empty': !node.children.length, 'is-collapsed': collapsed }" :aria-label="collapsed ? 'Expand' : 'Collapse'" :tabindex="node.children.length ? 0 : -1" @click="emit('toggle')">
          <PIcon name="chevron-down" :size="12" />
        </button>

        <input v-if="editing" ref="input" v-model="draft" class="p-folder-row__input" maxlength="100" aria-label="Folder name" @keydown.enter.prevent="finish(true)" @keydown.esc.stop.prevent="finish(false)" @blur="finish(true)" />

        <button
          v-else
          type="button"
          class="p-folder-row__name p-nav-row"
          draggable="true"
          @click="emit('select')"
          @dblclick="startRename"
          @dragstart="(event) => event.dataTransfer?.setData('application/x-phantom-note', `folder:${node.folder.id}`)"
        >
          <PIcon name="layers" :size="13" />
          <span>{{ node.folder.name }}</span>
          <em>{{ node.folder.note_count || '' }}</em>
        </button>

        <template v-if="!editing">
          <template v-if="confirming">
            <button type="button" class="p-folder-row__act is-danger" @click="emit('remove'); confirming = false">Delete</button>
            <button type="button" class="p-folder-row__act" @click="confirming = false">Keep</button>
          </template>
          <div v-else class="p-folder-row__tools">
            <button type="button" class="p-folder-row__act" aria-label="New subfolder" title="New subfolder" @click="emit('subfolder')"><PIcon name="plus" :size="12" /></button>
            <button type="button" class="p-folder-row__act" aria-label="Rename folder" title="Rename" @click="startRename">Aa</button>
            <button type="button" class="p-folder-row__act" aria-label="Delete folder" title="Delete (notes move up)" @click="confirming = true"><PIcon name="close" :size="12" /></button>
          </div>
        </template>
      </div>
    </ContextMenuTrigger>

    <ContextMenuContent class="w-52">
      <ContextMenuItem @select="startRename"><PIcon name="decoder" :size="14" /> Rename</ContextMenuItem>
      <ContextMenuItem @select="emit('subfolder')"><PIcon name="plus" :size="14" /> New subfolder</ContextMenuItem>
      <ContextMenuSeparator class="bg-hair" />
      <ContextMenuItem class="p-folder-row__menu-danger" @select="confirming = true"><PIcon name="trash" :size="14" /> Delete…</ContextMenuItem>
    </ContextMenuContent>
  </ContextMenu>
</template>

<style scoped>
.p-folder-row__menu-danger {
  color: var(--err);
}

.p-folder-row {
  display: flex;
  align-items: center;
  gap: 2px;
  min-height: 30px;
  padding-right: 4px;
  border-radius: var(--r-2);
  transition: background-color var(--dur-fast) var(--ease);
}

.p-folder-row:hover,
.p-folder-row.is-active {
  background: var(--hover);
}

.p-folder-row.is-over {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 40%, transparent);
}

.p-folder-row__chev {
  width: 18px;
  height: 22px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--fg-faint);
  transition: transform var(--dur-fast) var(--ease);
}

.p-folder-row__chev.is-collapsed {
  transform: rotate(-90deg);
}

.p-folder-row__chev.is-empty {
  visibility: hidden;
}

.p-folder-row__name {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  height: 28px;
  text-align: left;
  font-size: 13px;
  color: var(--fg-muted);
}

.p-folder-row.is-active .p-folder-row__name {
  color: var(--fg);
}

.p-folder-row__name span {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-folder-row__name em {
  font-style: normal;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-faint);
}

.p-folder-row__input {
  flex: 1;
  min-width: 0;
  height: 26px;
  padding: 0 8px;
  border: 0;
  border-radius: var(--r-1);
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  font-size: 13px;
  color: var(--fg);
}

.p-folder-row__tools {
  display: flex;
  opacity: 0;
  transition: opacity var(--dur-fast) var(--ease);
}

.p-folder-row:hover .p-folder-row__tools,
.p-folder-row:focus-within .p-folder-row__tools {
  opacity: 1;
}

.p-folder-row__act {
  min-width: 24px;
  height: 24px;
  padding: 0 4px;
  border-radius: 5px;
  font-size: 11px;
  font-weight: 600;
  color: var(--fg-faint);
}

.p-folder-row__act:hover {
  color: var(--fg);
  background: var(--active);
}

.p-folder-row__act.is-danger {
  color: #fff;
  background: var(--danger-solid);
}
</style>

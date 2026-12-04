<script setup lang="ts">
/**
 * One folder in the notes sidebar. Click filters the list by it, the
 * chevron folds its subfolders, double click renames it in place. Notes
 * and folders dropped on it move into it. Its menu adds a subfolder,
 * renames, or deletes with an in-place confirmation (notes move up);
 * the same actions, and showing its notes, are on its right-click menu
 * (also Shift+F10 on the folder). F2 renames, Delete asks to delete.
 * Files reuses it with its own "show" label and count.
 */

import { nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { ContextMenu, ContextMenuContent, ContextMenuItem, ContextMenuLabel, ContextMenuSeparator, ContextMenuShortcut, ContextMenuTrigger } from '@/components/ui/context-menu'
import { onMenuKey } from '@/utils/menuKey'
import type { FolderNode } from '@/utils/notes/folders'

interface Props {
  node:       FolderNode
  active:     boolean
  collapsed:  boolean
  showLabel?: string
  count?:     number | null
}

const props = withDefaults(defineProps<Props>(), {
  showLabel: 'Show its notes',
  count:     undefined,
})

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

/**
 * Keep focus in the rename field when the menu started a rename.
 */
function settleFocus(event: Event): void {
  if (editing.value) {
    event.preventDefault()
  }
}

function onKey(event: KeyboardEvent): void {
  if (event.key === 'F2') {
    event.preventDefault()
    void startRename()
  } else if (event.key === 'Delete') {
    event.preventDefault()
    confirming.value = true
  } else {
    onMenuKey(event)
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
          @keydown="onKey"
          @dragstart="(event) => event.dataTransfer?.setData('application/x-phantom-note', `folder:${node.folder.id}`)"
        >
          <PIcon :name="collapsed || !node.children.length ? 'folder' : 'folder-open'" :size="14" />
          <span>{{ node.folder.name }}</span>
          <em>{{ (count === undefined ? node.folder.note_count : count) || '' }}</em>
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

    <ContextMenuContent class="w-52" @close-auto-focus="settleFocus">
      <ContextMenuLabel class="p-folder-row__menu-label">{{ node.folder.name }}</ContextMenuLabel>
      <ContextMenuItem @select="emit('select')"><PIcon name="note" :size="14" /> {{ showLabel }}</ContextMenuItem>
      <ContextMenuItem @select="startRename"><PIcon name="decoder" :size="14" /> Rename <ContextMenuShortcut>F2</ContextMenuShortcut></ContextMenuItem>
      <ContextMenuItem @select="emit('subfolder')"><PIcon name="plus" :size="14" /> New subfolder</ContextMenuItem>
      <ContextMenuSeparator class="bg-hair" />
      <ContextMenuItem class="p-folder-row__menu-danger" @select="confirming = true"><PIcon name="trash" :size="14" /> Delete… <ContextMenuShortcut>Del</ContextMenuShortcut></ContextMenuItem>
    </ContextMenuContent>
  </ContextMenu>
</template>

<style scoped src="./folder-row.css"></style>

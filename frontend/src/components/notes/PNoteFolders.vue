<script setup lang="ts">
/**
 * Folders section of the notes sidebar: All notes, Unfiled, and the
 * folder tree. A new folder is named in place; notes and folders are
 * moved by dragging them onto a folder (or onto Unfiled for the top
 * level). A folder is never moved into its own subtree.
 */

import { computed, nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useNoteFoldersStore } from '@/stores/noteFolders'
import { useNotesStore, type FolderFilter } from '@/stores/notes'
import { useUiStore } from '@/stores/ui'
import { subtreeIds, visibleFolders } from '@/utils/notes/folders'
import PNoteFolderRow from './PNoteFolderRow.vue'

const notes = useNotesStore()
const folders = useNoteFoldersStore()
const ui = useUiStore()

const creating = ref<number | null | undefined>(undefined)
const draft = ref<string>('')
const input = ref<HTMLInputElement | null>(null)

const rows = computed(() => visibleFolders(folders.tree, folders.collapsed))

async function startCreate(parentId: number | null): Promise<void> {
  creating.value = parentId
  draft.value = ''
  await nextTick()
  input.value?.focus()
}

async function create(): Promise<void> {
  if (creating.value === undefined) {
    return
  }

  const name = draft.value.trim()
  const parent = creating.value

  creating.value = undefined
  draft.value = ''

  if (name) {
    await folders.create(name, parent)
  }
}

function select(folder: FolderFilter): void {
  notes.filter.folder = notes.filter.folder === folder && folder !== 'all' ? 'all' : folder
}

async function drop(payload: string, target: number | null): Promise<void> {
  const [kind, raw] = payload.split(':')
  const id = Number(raw)

  if (kind === 'note') {
    await notes.update(id, { folder_id: target }).then(() => Promise.all([notes.load(), folders.load()])).catch(ui.fail)
  } else if (kind === 'folder' && (target === null || !subtreeIds(folders.folders, id).has(target))) {
    await folders.move(id, target)
  }
}

function onUnfiledDrop(event: DragEvent): void {
  const payload = event.dataTransfer?.getData('application/x-phantom-note')

  if (payload) {
    void drop(payload, null)
  }
}
</script>

<template>
  <section class="p-note-folders" aria-label="Folders">
    <div class="p-note-folders__head">
      <span>Folders</span>
      <button type="button" aria-label="New folder" title="New folder" @click="startCreate(null)"><PIcon name="plus" :size="13" /></button>
    </div>

    <button type="button" class="p-note-folders__fixed p-nav-row" :class="{ 'is-active': notes.filter.folder === 'all' }" @click="select('all')">All notes</button>
    <button
      type="button"
      class="p-note-folders__fixed p-nav-row"
      :class="{ 'is-active': notes.filter.folder === 'unfiled' }"
      @click="select('unfiled')"
      @dragover.prevent
      @drop.prevent="onUnfiledDrop"
    >
      Unfiled
    </button>

    <template v-for="row in rows" :key="row.folder.id">
      <PNoteFolderRow
        :node="row"
        :active="notes.filter.folder === row.folder.id"
        :collapsed="folders.collapsed.has(row.folder.id)"
        @select="select(row.folder.id)"
        @toggle="folders.toggle(row.folder.id)"
        @rename="(name) => folders.rename(row.folder.id, name)"
        @remove="folders.remove(row.folder.id).then(() => notes.load())"
        @subfolder="startCreate(row.folder.id)"
        @drop="(payload) => drop(payload, row.folder.id)"
      />
      <input
        v-if="creating === row.folder.id"
        ref="input"
        v-model="draft"
        class="p-note-folders__input"
        :style="{ marginLeft: `${20 + (row.depth + 1) * 14}px` }"
        placeholder="Folder name"
        maxlength="100"
        aria-label="New folder name"
        @keydown.enter.prevent="create"
        @keydown.esc.stop.prevent="creating = undefined"
        @blur="create"
      />
    </template>

    <input
      v-if="creating === null"
      ref="input"
      v-model="draft"
      class="p-note-folders__input"
      placeholder="Folder name"
      maxlength="100"
      aria-label="New folder name"
      @keydown.enter.prevent="create"
      @keydown.esc.stop.prevent="creating = undefined"
      @blur="create"
    />
  </section>
</template>

<style scoped>
.p-note-folders {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-note-folders__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  padding: 10px 6px 4px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-note-folders__head button {
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 5px;
  color: var(--fg-faint);
}

.p-note-folders__head button:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-note-folders__fixed {
  height: 30px;
  padding: 0 10px 0 26px;
  border-radius: var(--r-2);
  text-align: left;
  font-size: 13px;
  color: var(--fg-muted);
}

.p-note-folders__fixed:hover,
.p-note-folders__fixed.is-active {
  color: var(--fg);
  background: var(--hover);
}

.p-note-folders__input {
  height: 28px;
  margin: 2px 6px 2px 26px;
  padding: 0 8px;
  border: 0;
  border-radius: var(--r-1);
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  font-size: 13px;
  color: var(--fg);
}
</style>

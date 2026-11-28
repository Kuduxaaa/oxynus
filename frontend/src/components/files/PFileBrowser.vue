<script setup lang="ts">
/**
 * The files of the place shown: where you are (a folder path or a
 * place), sort and list or grid view, then the files. Column headers
 * sort; a selection of several files gets a bar with bulk actions (move
 * is a drag onto a folder). Files dropped from the computer upload into
 * the folder shown. Arrow keys move between files, Ctrl+A selects all,
 * Escape clears the selection; in the trash, Empty trash asks first.
 */

import { computed, nextTick, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import type { FileSort, VaultFile } from '@/api/fileTypes'
import type { MessageKey } from '@/i18n'
import { t, tn } from '@/i18n'
import { useFilesStore } from '@/stores/files'
import { useNoteFoldersStore } from '@/stores/noteFolders'
import { folderPath } from '@/utils/notes/folders'
import PFileRow from './PFileRow.vue'

const emit = defineEmits<{
  upload: []
  create: []
}>()

const files = useFilesStore()
const folders = useNoteFoldersStore()

const over = ref<boolean>(false)
const emptying = ref<boolean>(false)
const list = ref<HTMLElement | null>(null)

let anchor: number | null = null

const COLUMNS: { id: FileSort; key: MessageKey }[] = [
  { id: 'name', key: 'files.columns.name' },
  { id: 'kind', key: 'files.columns.kind' },
  { id: 'size', key: 'files.columns.size' },
  { id: 'updated', key: 'files.columns.updated' },
]

const where = computed<string>(() => (typeof files.place === 'number'
  ? folderPath(folders.folders, files.place) || t('files.place.all')
  : t(`files.place.${files.place}`)))

const trash = computed<boolean>(() => files.place === 'trash')
const archived = computed<boolean>(() => files.place === 'archived')
const canAdd = computed<boolean>(() => !trash.value && !archived.value && files.place !== 'recent')
const several = computed<VaultFile[]>(() => (files.selected.size > 1 ? files.selection : []))

const viewOptions = computed(() => [
  { value: 'list' as const, label: t('files.view.list') },
  { value: 'grid' as const, label: t('files.view.grid') },
])

function sortBy(id: FileSort): void {
  if (files.sort === id) {
    files.order = files.order === 'asc' ? 'desc' : 'asc'
  } else {
    files.sort = id
    files.order = id === 'name' || id === 'kind' ? 'asc' : 'desc'
  }
}

function pick(file: VaultFile, mode: 'one' | 'add' | 'range'): void {
  const index = files.items.findIndex((item) => item.id === file.id)

  if (mode === 'range' && anchor !== null) {
    const [from, to] = [Math.min(anchor, index), Math.max(anchor, index)]

    files.selected = new Set(files.items.slice(from, to + 1).map((item) => item.id))

    return
  }

  anchor = index
  files.toggle(file.id, mode === 'add')
}

function focusRow(index: number): void {
  const rows = list.value?.querySelectorAll<HTMLElement>('.p-file-row__hit') ?? []
  const row = rows[Math.max(0, Math.min(index, rows.length - 1))]

  row?.focus()
}

function onKey(event: KeyboardEvent): void {
  const rows = [...(list.value?.querySelectorAll<HTMLElement>('.p-file-row__hit') ?? [])]
  const at = rows.indexOf(document.activeElement as HTMLElement)
  const step = files.view === 'grid' ? Math.max(1, Math.round((list.value?.clientWidth ?? 600) / 180)) : 1

  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'a' && at >= 0) {
    event.preventDefault()
    files.selectAll()
  } else if (event.key === 'Escape' && files.selected.size) {
    files.selected = new Set()
  } else if (at >= 0 && ['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight'].includes(event.key)) {
    const move = { ArrowDown: step, ArrowUp: -step, ArrowRight: files.view === 'grid' ? 1 : 0, ArrowLeft: files.view === 'grid' ? -1 : 0 }[event.key] ?? 0

    if (move) {
      event.preventDefault()
      focusRow(at + move)

      const next = files.items[Math.max(0, Math.min(at + move, files.items.length - 1))]

      if (next) {
        if (event.shiftKey) {
          pick(next, 'range')
        } else {
          anchor = files.items.indexOf(next)
          files.toggle(next.id)
        }
      }
    }
  }
}

function onDrop(event: DragEvent): void {
  over.value = false

  const dropped = [...(event.dataTransfer?.files ?? [])]

  if (dropped.length && canAdd.value) {
    void files.upload(dropped)
  }
}

function onDragOver(event: DragEvent): void {
  if (canAdd.value && event.dataTransfer?.types.includes('Files')) {
    over.value = true
  }
}

async function empty(): Promise<void> {
  emptying.value = false
  await files.emptyTrash()
  await nextTick()
}

function ids(): number[] {
  return several.value.map((item) => item.id)
}
</script>

<template>
  <section
    class="p-file-browser"
    :class="{ 'is-over': over }"
    :aria-label="where"
    @dragover.prevent="onDragOver"
    @dragleave.self="over = false"
    @drop.prevent="onDrop"
  >
    <header class="p-file-browser__head">
      <div class="p-file-browser__where">
        <h1>{{ where }}</h1>
        <span>{{ tn('files.browser.count', files.total) }}</span>
      </div>

      <div class="p-file-browser__tools">
        <template v-if="trash && files.items.length">
          <template v-if="emptying">
            <span class="p-file-browser__ask">{{ t('files.browser.emptyAsk') }}</span>
            <PButton variant="accent" size="sm" @click="empty">{{ t('files.browser.emptyConfirm') }}</PButton>
            <PButton variant="ghost" size="sm" @click="emptying = false">{{ t('files.browser.keep') }}</PButton>
          </template>
          <PButton v-else variant="secondary" size="sm" @click="emptying = true">
            <template #icon><PIcon name="trash" :size="12" /></template>
            {{ t('files.browser.empty') }}
          </PButton>
        </template>

        <template v-if="canAdd">
          <PButton variant="secondary" size="sm" @click="emit('create')">
            <template #icon><PIcon name="plus" :size="12" /></template>
            {{ t('files.side.newFile') }}
          </PButton>
          <PButton variant="secondary" size="sm" @click="emit('upload')">
            <template #icon><PIcon name="upload" :size="12" /></template>
            {{ t('files.side.upload') }}
          </PButton>
        </template>

        <PSegmented v-model="files.view" :options="viewOptions" :label="t('files.view.label')" />
      </div>
    </header>

    <div v-if="several.length" class="p-file-browser__bulk" role="toolbar" :aria-label="t('files.bulk.label')">
      <strong>{{ tn('files.bulk.selected', several.length) }}</strong>
      <template v-if="trash">
        <PButton variant="ghost" size="sm" @click="files.restore(ids())">{{ t('menus.file.restore') }}</PButton>
        <PButton variant="ghost" size="sm" @click="files.purge(ids())">{{ t('menus.file.purge') }}</PButton>
      </template>
      <template v-else>
        <PButton v-if="archived" variant="ghost" size="sm" @click="files.archive(ids(), false)">{{ t('menus.file.unarchive') }}</PButton>
        <PButton v-else variant="ghost" size="sm" @click="files.archive(ids(), true)">{{ t('menus.file.archive') }}</PButton>
        <PButton variant="ghost" size="sm" @click="files.trash(ids())">{{ t('menus.file.trash') }}</PButton>
      </template>
      <span class="p-file-browser__hint">{{ t('files.bulk.moveHint') }}</span>
      <button type="button" class="p-file-browser__clear" @click="files.selected = new Set()">{{ t('files.bulk.clear') }}</button>
    </div>

    <div v-if="files.view === 'list' && files.items.length" class="p-file-browser__columns" role="row">
      <span />
      <button
        v-for="column in COLUMNS"
        :key="column.id"
        type="button"
        :class="{ 'is-on': files.sort === column.id, 'is-end': column.id === 'size' }"
        :aria-sort="files.sort === column.id ? (files.order === 'asc' ? 'ascending' : 'descending') : 'none'"
        @click="sortBy(column.id)"
      >
        {{ t(column.key) }}
        <PIcon v-if="files.sort === column.id" name="chevron-down" :size="11" :class="{ 'is-up': files.order === 'asc' }" />
      </button>
    </div>

    <div
      v-if="files.items.length"
      ref="list"
      class="p-file-browser__list"
      :class="{ 'is-grid': files.view === 'grid' }"
      role="grid"
      :aria-multiselectable="true"
      @keydown="onKey"
    >
      <PFileRow
        v-for="file in files.items"
        :key="file.id"
        :file="file"
        :selected="files.selected.has(file.id)"
        :tile="files.view === 'grid'"
        @pick="(mode) => pick(file, mode)"
        @open="files.open(file.id)"
      />
    </div>

    <div v-else-if="files.loading && !files.loaded" class="p-file-browser__loading" role="status" aria-busy="true">
      <span v-for="index in 6" :key="index" class="phantom-skeleton" aria-hidden="true" />
    </div>

    <PEmptyTorii
      v-else
      :title="files.search ? t('files.empty.noMatch') : t(`files.empty.${trash ? 'trash' : archived ? 'archived' : 'title'}`)"
      :hint="files.search || trash || archived ? '' : t('files.empty.hint')"
    >
      <template v-if="canAdd && !files.search" #action>
        <PButton variant="secondary" @click="emit('upload')">
          <template #icon><PIcon name="upload" :size="12" /></template>
          {{ t('files.side.upload') }}
        </PButton>
      </template>
    </PEmptyTorii>

    <p v-if="files.uploading" class="p-file-browser__uploading" role="status">{{ tn('files.browser.uploading', files.uploading) }}</p>
    <div v-if="over" class="p-file-browser__drop" aria-hidden="true">{{ t('files.browser.dropHere', { where }) }}</div>
  </section>
</template>

<style scoped src="./file-browser.css"></style>

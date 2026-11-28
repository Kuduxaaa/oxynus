<script setup lang="ts">
/**
 * Notes search: every word in the title or body, on the backend, as you
 * type (150 ms). `/` or Ctrl/Cmd+Shift+F focuses it from anywhere on the
 * Notes page; Escape clears it (and leaves it when already empty); the
 * down arrow moves into the results. While a folder is selected a chip
 * says the search is limited to it, and a line counts the matches.
 */

import { computed, ref, watch } from 'vue'
import { useEventListener, watchDebounced } from '@vueuse/core'
import PIcon from '@/components/atoms/PIcon.vue'
import { useNoteFoldersStore } from '@/stores/noteFolders'
import { useNotesStore } from '@/stores/notes'
import { resultLine } from '@/utils/notes/listView'
import { isKey } from '@/utils/keys'

interface Props {
  count: number
}

const props = defineProps<Props>()

const emit = defineEmits<{ down: [] }>()

const notes = useNotesStore()
const folders = useNoteFoldersStore()

const field = ref<HTMLInputElement | null>(null)
const text = ref<string>(notes.filter.search)

const scope = computed<string | null>(() => {
  const folder = notes.filter.folder

  if (folder === 'unfiled') {
    return 'Unfiled'
  }

  return typeof folder === 'number' ? folders.folders.find((item) => item.id === folder)?.name ?? null : null
})

const searching = computed<boolean>(() => notes.loading && Boolean(notes.filter.search))
const settled = computed<boolean>(() => text.value.trim() === notes.filter.search.trim())

watchDebounced(text, (value) => (notes.filter.search = value), { debounce: 150 })
watch(() => notes.filter.search, (value) => {
  if (value !== text.value) {
    text.value = value
  }
})

function clear(): void {
  text.value = ''
  notes.filter.search = ''
}

function onKey(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()

    if (text.value) {
      clear()
    } else {
      field.value?.blur()
    }
  } else if (event.key === 'ArrowDown') {
    event.preventDefault()
    emit('down')
  }
}

function editable(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null

  return Boolean(element?.closest('input, textarea, select, [contenteditable="true"]'))
}

useEventListener(window, 'keydown', (event: KeyboardEvent) => {
  const shortcut = (event.ctrlKey || event.metaKey) && event.shiftKey && isKey(event, 'f')
  const slash = event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !editable(event.target)

  if (shortcut || slash) {
    event.preventDefault()
    field.value?.focus()
    field.value?.select()
  }
})

defineExpose({ focus: () => field.value?.focus() })
</script>

<template>
  <div class="p-note-search">
    <label class="p-note-search__box" :class="{ 'is-busy': searching }">
      <PIcon name="search" :size="13" />
      <input
        ref="field"
        v-model="text"
        type="search"
        placeholder="Search notes"
        aria-label="Search notes"
        aria-keyshortcuts="/ Control+Shift+F"
        autocomplete="off"
        spellcheck="false"
        @keydown="onKey"
      />
      <span v-if="searching" class="p-note-search__spin" aria-hidden="true" />
      <kbd v-else-if="!text">/</kbd>
      <button v-else type="button" class="p-note-search__clear" aria-label="Clear search" @click="clear">
        <PIcon name="close" :size="11" />
      </button>
    </label>

    <div v-if="scope" class="p-note-search__scope">
      <span>in <b>{{ scope }}</b></span>
      <button type="button" :aria-label="`Search every folder, not only ${scope}`" @click="notes.filter.folder = 'all'">
        <PIcon name="close" :size="10" />
      </button>
    </div>

    <p v-if="notes.filter.search.trim()" class="p-note-search__result" :class="{ 'is-stale': !settled || searching }" aria-live="polite">
      <span>{{ resultLine(props.count, Boolean(notes.cursor), notes.filter.search) }}</span>
      <button type="button" @click="clear">Clear</button>
    </p>
  </div>
</template>

<style scoped src="./note-search.css"></style>

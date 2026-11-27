<script setup lang="ts">
/**
 * Notes sidebar: search (on the backend, every word in title or body),
 * a new note from scratch or a research template, quick filters (pinned,
 * archived, one tag), the folders, and the matching notes.
 */

import { computed, ref, watch } from 'vue'
import { watchDebounced } from '@vueuse/core'
import PIcon from '@/components/atoms/PIcon.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import type { NoteTemplate } from '@/api/notesTypes'
import { useAnnotationsStore } from '@/stores/annotations'
import { useNotesStore } from '@/stores/notes'
import PNoteFolders from './PNoteFolders.vue'
import PNoteList from './PNoteList.vue'

const notes = useNotesStore()
const annotations = useAnnotationsStore()

const search = ref<string>(notes.filter.search)

const footer = computed<string>(() => `${notes.notes.length}${notes.cursor ? '+' : ''} notes`)

watchDebounced(search, (value) => (notes.filter.search = value), { debounce: 250 })
watch(() => notes.filter.search, (value) => (search.value = value))

function create(template: NoteTemplate | null): void {
  void notes.create(template ? { template: template.name } : { title: 'Untitled' })
}
</script>

<template>
  <PSecondaryNav title="Notes" :footer="footer">
    <template #action>
      <DropdownMenu @update:open="(open) => open && notes.loadTemplates()">
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-notes-side__new" aria-label="New note" title="New note">
            <PIcon name="plus" :size="14" />
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="end" :side-offset="6" class="w-64">
          <DropdownMenuItem @select="create(null)">
            <PIcon name="note" :size="14" />
            Blank note
          </DropdownMenuItem>
          <DropdownMenuSeparator v-if="notes.templates.length" class="bg-hair" />
          <DropdownMenuLabel v-if="notes.templates.length" class="p-notes-side__label">From a template</DropdownMenuLabel>
          <DropdownMenuItem v-for="template in notes.templates" :key="template.name" class="p-notes-side__template" @select="create(template)">
            <strong>{{ template.title.replace(" {date}", "") }}</strong>
            <span>{{ template.description }}</span>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </template>

    <div class="p-notes-side">
      <label class="p-notes-side__search">
        <PIcon name="search" :size="13" />
        <input v-model="search" type="search" placeholder="Search notes" aria-label="Search notes" autocomplete="off" />
      </label>

      <div class="p-notes-side__filters">
        <button type="button" :class="{ 'is-on': notes.filter.pinned }" :aria-pressed="notes.filter.pinned" @click="notes.filter.pinned = !notes.filter.pinned">
          <PIcon name="star" :size="12" /> Pinned
        </button>
        <button type="button" :class="{ 'is-on': notes.filter.archived }" :aria-pressed="notes.filter.archived" @click="notes.filter.archived = !notes.filter.archived">
          <PIcon name="archive" :size="12" /> Archived
        </button>
        <select v-if="annotations.tags.length" v-model="notes.filter.tag" aria-label="Filter by tag" :class="{ 'is-on': notes.filter.tag !== null }">
          <option :value="null">Any tag</option>
          <option v-for="tag in annotations.tags" :key="tag.id" :value="tag.id">{{ tag.name }}</option>
        </select>
      </div>

      <PNoteFolders />
      <PNoteList />
    </div>
  </PSecondaryNav>
</template>

<style scoped>
.p-notes-side {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.p-notes-side__new {
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 5px;
  color: var(--fg-subtle);
}

.p-notes-side__new:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-notes-side__label {
  font-size: 11px;
  color: var(--fg-faint);
}

.p-notes-side__template {
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
}

.p-notes-side__template span {
  font-size: 11.5px;
  line-height: 1.4;
  color: var(--fg-faint);
}

.p-notes-side__search {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  padding: 0 10px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  color: var(--fg-faint);
}

.p-notes-side__search:focus-within {
  box-shadow: inset 0 0 0 1px var(--focus), 0 0 0 3px var(--accent-soft);
}

.p-notes-side__search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-size: 13px;
  color: var(--fg);
}

.p-notes-side__filters {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.p-notes-side__filters button,
.p-notes-side__filters select {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 26px;
  padding: 0 9px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  font-size: 12px;
  color: var(--fg-subtle);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-notes-side__filters .is-on {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}
</style>

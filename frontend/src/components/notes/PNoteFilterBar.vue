<script setup lang="ts">
/**
 * One compact filter bar for the notes list: Pinned and Archived as quick
 * toggles, a Filter menu (tags with their colours, template, open tasks,
 * written by an agent) and a Sort menu. Active filters show below as
 * removable chips with "Clear all". Tags, template, pinned and archived
 * filter on the backend; open tasks and agent filter the loaded notes.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { NoteTemplateName } from '@/api/notesTypes'
import { useNoteListView } from '@/composables/useNoteListView'
import { useAnnotationsStore } from '@/stores/annotations'
import { useNotesStore } from '@/stores/notes'
import { NOTE_SORTS, type NoteSort } from '@/utils/notes/listView'
import { tagHex } from '@/utils/tagColors'

const TEMPLATES: { value: NoteTemplateName; label: string }[] = [
  { value: 'journal',    label: 'Journal' },
  { value: 'hypothesis', label: 'Hypothesis' },
  { value: 'checklist',  label: 'Checklist' },
  { value: 'timeline',   label: 'Timeline' },
  { value: 'finding',    label: 'Finding write-up' },
]

const notes = useNotesStore()
const annotations = useAnnotationsStore()
const { sort, activeFilters, clearFilters } = useNoteListView()

const extra = computed<number>(() => notes.filter.tags.length + Number(notes.filter.template !== null) + Number(notes.filter.openTasks) + Number(notes.filter.agent))
const chosenTags = computed(() => notes.filter.tags.map((id) => annotations.tagById.get(id)).filter((tag) => tag !== undefined))
const templateLabel = computed<string | null>(() => TEMPLATES.find((item) => item.value === notes.filter.template)?.label ?? null)
const sortLabel = computed<string>(() => NOTE_SORTS.find((item) => item.value === sort.value)?.label ?? 'Last edited')

function toggleTag(id: number, on: boolean): void {
  notes.filter.tags = on ? [...notes.filter.tags, id] : notes.filter.tags.filter((item) => item !== id)
}

function setTemplate(value: string): void {
  notes.filter.template = value === 'any' ? null : value as NoteTemplateName
}
</script>

<template>
  <div class="p-note-filters">
    <div class="p-note-filters__row" role="toolbar" aria-label="Filter notes">
      <button type="button" class="p-note-filters__chip" :class="{ 'is-on': notes.filter.pinned }" :aria-pressed="notes.filter.pinned" @click="notes.filter.pinned = !notes.filter.pinned">
        <PIcon name="star" :size="11" /> Pinned
      </button>
      <button type="button" class="p-note-filters__chip" :class="{ 'is-on': notes.filter.archived }" :aria-pressed="notes.filter.archived" @click="notes.filter.archived = !notes.filter.archived">
        <PIcon name="archive" :size="11" /> Archived
      </button>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-note-filters__chip" :class="{ 'is-on': extra }">
            <PIcon name="filter" :size="11" /> Filter<em v-if="extra">{{ extra }}</em><span class="sr-only">, more filters</span>
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="start" :side-offset="6" class="w-56">
          <DropdownMenuLabel class="p-note-filters__label">Tags</DropdownMenuLabel>
          <p v-if="!annotations.tags.length" class="p-note-filters__none">No tags in this vault yet.</p>
          <DropdownMenuCheckboxItem
            v-for="tag in annotations.tags"
            :key="tag.id"
            :model-value="notes.filter.tags.includes(tag.id)"
            @update:model-value="(on) => toggleTag(tag.id, Boolean(on))"
            @select.prevent
          >
            <span class="p-note-filters__dot" :style="{ background: tagHex(tag.color) }" />
            {{ tag.name }}
          </DropdownMenuCheckboxItem>

          <DropdownMenuSeparator class="bg-hair" />
          <DropdownMenuLabel class="p-note-filters__label">Template</DropdownMenuLabel>
          <DropdownMenuRadioGroup :model-value="notes.filter.template ?? 'any'" @update:model-value="(value) => setTemplate(String(value))">
            <DropdownMenuRadioItem value="any" @select.prevent>Any</DropdownMenuRadioItem>
            <DropdownMenuRadioItem v-for="item in TEMPLATES" :key="item.value" :value="item.value" @select.prevent>{{ item.label }}</DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>

          <DropdownMenuSeparator class="bg-hair" />
          <DropdownMenuCheckboxItem v-model="notes.filter.openTasks" @select.prevent>Has open tasks</DropdownMenuCheckboxItem>
          <DropdownMenuCheckboxItem v-model="notes.filter.agent" @select.prevent>Written by an agent</DropdownMenuCheckboxItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-note-filters__sort" :aria-label="`Sort: ${sortLabel}`" :title="`Sort: ${sortLabel}`">
            <PIcon name="chevrons-up-down" :size="12" />
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="end" :side-offset="6" class="w-44">
          <DropdownMenuLabel class="p-note-filters__label">Sort by</DropdownMenuLabel>
          <DropdownMenuRadioGroup v-model="sort">
            <DropdownMenuRadioItem v-for="item in NOTE_SORTS" :key="item.value" :value="item.value as NoteSort">{{ item.label }}</DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>

    <TransitionGroup v-if="extra" tag="div" name="p-note-filters-chip" class="p-note-filters__active" aria-label="Active filters">
      <button v-for="tag in chosenTags" :key="`tag-${tag.id}`" type="button" class="p-note-filters__pill" :aria-label="`Remove tag filter ${tag.name}`" @click="toggleTag(tag.id, false)">
        <span class="p-note-filters__dot" :style="{ background: tagHex(tag.color) }" />{{ tag.name }}<PIcon name="close" :size="9" />
      </button>
      <button v-if="templateLabel" key="template" type="button" class="p-note-filters__pill" aria-label="Remove template filter" @click="notes.filter.template = null">
        {{ templateLabel }}<PIcon name="close" :size="9" />
      </button>
      <button v-if="notes.filter.openTasks" key="tasks" type="button" class="p-note-filters__pill" aria-label="Remove open tasks filter" @click="notes.filter.openTasks = false">
        Open tasks<PIcon name="close" :size="9" />
      </button>
      <button v-if="notes.filter.agent" key="agent" type="button" class="p-note-filters__pill" aria-label="Remove agent filter" @click="notes.filter.agent = false">
        By an agent<PIcon name="close" :size="9" />
      </button>
      <button v-if="activeFilters > 1" key="clear" type="button" class="p-note-filters__clear" @click="clearFilters">Clear all</button>
    </TransitionGroup>
  </div>
</template>

<style scoped src="./note-filters.css"></style>

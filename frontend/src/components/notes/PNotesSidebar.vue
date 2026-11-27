<script setup lang="ts">
/**
 * Notes sidebar: search (on the backend, every word in title or body), a
 * new note from scratch or a research template, one filter bar (pinned,
 * archived, tags, template, open tasks, agent, sort), the folders, and
 * the matching notes. The down arrow in the search moves into the list.
 */

import { computed, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import type { NoteTemplate } from '@/api/notesTypes'
import { useNoteListView } from '@/composables/useNoteListView'
import { useNotesStore } from '@/stores/notes'
import PNoteFilterBar from './PNoteFilterBar.vue'
import PNoteFolders from './PNoteFolders.vue'
import PNoteList from './PNoteList.vue'
import PNoteSearch from './PNoteSearch.vue'

const notes = useNotesStore()
const { ordered } = useNoteListView()

const list = ref<InstanceType<typeof PNoteList> | null>(null)

const footer = computed<string>(() => `${ordered.value.length}${notes.cursor ? '+' : ''} ${ordered.value.length === 1 && !notes.cursor ? 'note' : 'notes'}`)

function create(template: NoteTemplate | null): void {
  void notes.create(template ? { template: template.name } : { title: 'Untitled' })
}
</script>

<template>
  <PSecondaryNav title="Notes" :footer="footer">
    <template #action>
      <span class="p-notes-side__actions">
        <RouterLink
          :to="{ path: '/notes', query: { view: 'graph' } }"
          class="p-notes-side__new"
          :class="{ 'is-on': $route.query.view === 'graph' }"
          aria-label="Graph of notes and links"
          title="Graph"
        >
          <PIcon name="graph" :size="14" />
        </RouterLink>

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
      </span>
    </template>

    <div class="p-notes-side">
      <PNoteSearch :count="ordered.length" @down="list?.focusFirst()" />
      <PNoteFilterBar />
      <PNoteFolders />
      <PNoteList ref="list" />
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

.p-notes-side__new:hover,
.p-notes-side__new.is-on {
  color: var(--fg);
  background: var(--hover);
}

.p-notes-side__actions {
  display: inline-flex;
  align-items: center;
  gap: 2px;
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
</style>

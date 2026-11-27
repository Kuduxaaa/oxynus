<script setup lang="ts">
/**
 * Notes matching the sidebar filters: pinned first, then by last change,
 * with task progress and a first line. Rows drag onto folders.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { NoteSummary } from '@/api/notesTypes'
import { useNotesStore } from '@/stores/notes'
import { plainExcerpt } from '@/utils/notes/inline'
import { maskText } from '@/utils/secrets'
import { fmtRel } from '@/utils/time'

const notes = useNotesStore()

const ordered = computed<NoteSummary[]>(() => [...notes.notes].sort((a, b) => Number(b.pinned) - Number(a.pinned)))

function drag(event: DragEvent, note: NoteSummary): void {
  event.dataTransfer?.setData('application/x-phantom-note', `note:${note.id}`)
}
</script>

<template>
  <section class="p-note-list" aria-label="Notes">
    <div class="p-note-list__head">
      <span>{{ notes.filter.archived ? 'Archived' : 'Notes' }}</span>
      <em>{{ notes.notes.length }}{{ notes.cursor ? '+' : '' }}</em>
    </div>

    <div v-if="notes.loading && !notes.notes.length" class="p-note-list__loading" role="status" aria-busy="true" aria-label="Loading">
      <span v-for="index in 4" :key="index" class="phantom-skeleton" aria-hidden="true" />
    </div>

    <p v-else-if="notes.error" class="p-note-list__empty is-error">{{ notes.error }}</p>
    <p v-else-if="!notes.notes.length" class="p-note-list__empty">{{ notes.filter.search ? 'No note matches.' : 'No notes here yet.' }}</p>

    <button
      v-for="note in ordered"
      :key="note.id"
      type="button"
      class="p-note-list__row p-nav-row"
      :class="{ 'is-active': notes.active?.id === note.id }"
      draggable="true"
      @dragstart="(event) => drag(event, note)"
      @click="notes.open(note.id)"
    >
      <span class="p-note-list__title">
        <PIcon v-if="note.pinned" name="star" :size="11" />
        {{ maskText(note.title) }}
      </span>
      <span class="p-note-list__excerpt">{{ maskText(plainExcerpt(note.excerpt)) || 'Empty note' }}</span>
      <span class="p-note-list__meta">
        <span>{{ note.updated_at ? fmtRel(new Date(note.updated_at)) : '' }}</span>
        <span v-if="note.tasks_total">{{ note.tasks_done }}/{{ note.tasks_total }} done</span>
        <span v-if="note.link_count">{{ note.link_count }} {{ note.link_count === 1 ? 'link' : 'links' }}</span>
      </span>
    </button>

    <button v-if="notes.cursor" type="button" class="p-note-list__more" @click="notes.load(true)">Load more</button>
  </section>
</template>

<style scoped>
.p-note-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.p-note-list__head {
  display: flex;
  justify-content: space-between;
  padding: 14px 6px 4px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-note-list__head em {
  font-style: normal;
  font-family: var(--font-mono);
}

.p-note-list__row {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 10px;
  border-radius: var(--r-2);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-note-list__row:hover {
  background: var(--hover);
}

.p-note-list__row.is-active,
.p-note-list__row.is-active:hover {
  background: var(--selected);
}

.p-note-list__row.is-active .p-note-list__excerpt {
  color: var(--fg-muted);
}

.p-note-list__title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--fg);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.p-note-list__title :deep(svg) {
  flex-shrink: 0;
  color: var(--accent);
}

.p-note-list__excerpt {
  font-size: 12px;
  line-height: 1.45;
  color: var(--fg-subtle);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.p-note-list__meta {
  display: flex;
  gap: 10px;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-note-list__empty {
  margin: 0;
  padding: 6px 10px;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-note-list__empty.is-error {
  color: var(--err);
}

.p-note-list__loading {
  display: grid;
  gap: 6px;
}

.p-note-list__loading span {
  height: 52px;
  border-radius: var(--r-2);
}

.p-note-list__more {
  margin-top: 4px;
  height: 28px;
  border-radius: var(--r-2);
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-note-list__more:hover {
  background: var(--hover);
  color: var(--fg);
}
</style>

<script setup lang="ts">
/**
 * Quiet footer under the note: word count, reading time and task
 * progress, who last wrote it (you or an agent), and the keys that make
 * writing faster, including how to link.
 */

import { computed } from 'vue'
import type { Note } from '@/api/notesTypes'
import { plainExcerpt } from '@/utils/notes/inline'

interface Props {
  note: Note
  body: string
}

const props = defineProps<Props>()

const words = computed<number>(() => {
  const text = plainExcerpt(props.body)

  return text ? text.split(/\s+/).length : 0
})

const minutes = computed<number>(() => Math.max(1, Math.round(words.value / 220)))
const isMac = /mac/i.test(navigator.platform)
const mod = isMac ? '⌘' : 'Ctrl'
</script>

<template>
  <footer class="p-note-foot">
    <span>{{ words.toLocaleString() }} {{ words === 1 ? 'word' : 'words' }}</span>
    <span v-if="words">{{ minutes }} min read</span>
    <span v-if="note.tasks_total">{{ note.tasks_done }}/{{ note.tasks_total }} tasks</span>
    <span v-if="note.actor === 'agent'" class="p-note-foot__agent">Written by an agent</span>

    <span class="p-note-foot__keys">
      <kbd>/</kbd> blocks
      <kbd>[[</kbd> link a request, finding, target or note
      <kbd>{{ mod }} S</kbd> save
    </span>
  </footer>
</template>

<style scoped>
.p-note-foot {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 16px;
  padding-top: 12px;
  box-shadow: inset 0 1px 0 var(--line-soft);
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-note-foot__agent {
  padding: 1px 7px;
  border-radius: 999px;
  color: var(--fg-subtle);
  background: var(--surface-3);
}

.p-note-foot__keys {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.p-note-foot kbd {
  padding: 0 5px;
  border-radius: 4px;
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--fg-subtle);
}

.p-note-foot kbd:not(:first-child) {
  margin-left: 8px;
}
</style>

<script setup lang="ts">
/**
 * The open note: header, tags, and the body in write, split or read
 * view. Read view renders the Markdown safely, lets task items be ticked
 * (saved like any edit) and masks credentials until revealed for this
 * note. Editing autosaves.
 */

import { computed, ref, watch } from 'vue'
import { useLocalStorage } from '@vueuse/core'
import type { Note, NoteLink } from '@/api/notesTypes'
import { useNoteAutosave } from '@/composables/useNoteAutosave'
import { parseMarkdown } from '@/utils/notes/markdown'
import type { NoteMode } from '@/utils/notes/objects'
import { toggleTask } from '@/utils/notes/tasks'
import { findSecrets } from '@/utils/secrets'
import PNoteHeader from './PNoteHeader.vue'
import PNoteMarkdown from './PNoteMarkdown.vue'
import PNoteRail from './PNoteRail.vue'
import PNoteTags from './PNoteTags.vue'
import PNoteWriter from './PNoteWriter.vue'

interface Props {
  note: Note
}

const props = defineProps<Props>()

const mode = useLocalStorage<NoteMode>('phantom.notes.mode', 'write')
const rail = useLocalStorage<boolean>('phantom.notes.rail', true)

const { title, body, state, dirty, save } = useNoteAutosave()

const reveal = ref<boolean>(false)

const blocks = computed(() => parseMarkdown(body.value))
const links = computed(() => new Map<string, NoteLink>(props.note.links.map((link) => [`${link.kind}:${link.id}`, link])))
const secrets = computed<number>(() => findSecrets(body.value).length)

watch(() => props.note.id, () => (reveal.value = false))

function toggle(line: number): void {
  body.value = toggleTask(body.value, line)
}
</script>

<template>
  <div class="p-note-editor" :class="{ 'has-rail': rail }">
    <article class="p-note-editor__page">
      <PNoteHeader v-model:title="title" v-model:mode="mode" v-model:rail="rail" :note="note" :state="state" :dirty="dirty" />

      <PNoteTags :note="note" />

      <div v-if="secrets" class="p-note-editor__secrets">
        <span v-if="mode === 'write'">{{ secrets }} {{ secrets === 1 ? 'credential is' : 'credentials are' }} shown while writing; masked when reading and in exports</span>
        <template v-else>
          <span>{{ secrets }} {{ secrets === 1 ? 'credential' : 'credentials' }} masked in the reading view</span>
          <button type="button" @click="reveal = !reveal">{{ reveal ? 'Mask again' : 'Reveal' }}</button>
        </template>
      </div>

      <div class="p-note-editor__body" :class="`is-${mode}`">
        <PNoteWriter v-if="mode !== 'read'" v-model="body" :note-id="note.id" />

        <div v-if="mode !== 'write'" class="p-note-editor__preview" aria-label="Reading view">
          <PNoteMarkdown v-if="body.trim()" :blocks="blocks" :reveal="reveal" :links="links" @toggle="toggle" />
          <p v-else class="p-note-editor__empty">Nothing written yet.</p>
        </div>
      </div>
    </article>

    <PNoteRail v-if="rail" :note="note" :body="body" :flush="save" />
  </div>
</template>

<style scoped>
.p-note-editor {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
}

.p-note-editor.has-rail {
  grid-template-columns: minmax(0, 1fr) 300px;
}

.p-note-editor__page {
  min-height: 0;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 36px 48px 120px;
}

.p-note-editor__page > * {
  width: 100%;
  max-width: 760px;
  margin: 0 auto;
}

.p-note-editor__body.is-split {
  max-width: 1200px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 32px;
}

.p-note-editor__preview {
  font-size: 15px;
  line-height: 1.75;
  color: var(--fg-muted);
  overflow-wrap: anywhere;
}

.p-note-editor__body.is-split .p-note-editor__preview {
  padding-left: 32px;
  box-shadow: inset 1px 0 0 var(--line-soft);
}

.p-note-editor__empty {
  margin: 0;
  color: var(--fg-faint);
}

.p-note-editor__secrets {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  border-radius: var(--r-2);
  background: var(--surface-2);
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-note-editor__secrets button {
  font-weight: 600;
  color: var(--fg);
}
</style>

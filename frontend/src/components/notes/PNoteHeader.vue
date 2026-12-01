<script setup lang="ts">
/**
 * Top of the open note: the title written in place, save state, the
 * live / source / read switch, export, the note's file in Files, pin,
 * archive and delete (confirmed in place), and the side panel toggle.
 */

import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Note } from '@/api/notesTypes'
import type { SaveState } from '@/composables/useNoteAutosave'
import { useNotesStore } from '@/stores/notes'
import type { NoteMode } from '@/utils/notes/objects'
import { useUiStore } from '@/stores/ui'
import PNoteExport from './PNoteExport.vue'

interface Props {
  note:    Note
  state:   SaveState
  savedAt: number
  dirty:   boolean
  flush:   () => Promise<void>
}

const props = defineProps<Props>()

const title = defineModel<string>('title', { required: true })
const mode = defineModel<NoteMode>('mode', { required: true })
const rail = defineModel<boolean>('rail', { required: true })

const notes = useNotesStore()
const router = useRouter()
const ui = useUiStore()

const confirming = ref<boolean>(false)

const MODES: { value: NoteMode; label: string }[] = [
  { value: 'live',   label: 'Live' },
  { value: 'source', label: 'Source' },
  { value: 'read',   label: 'Read' },
]

watch(() => props.note.id, () => (confirming.value = false))

function pin(): void {
  notes.update(props.note.id, { pinned: !props.note.pinned }).catch(ui.fail)
}

/**
 * The note's Markdown file in Files, saved first so it shows this text.
 */
async function showFile(): Promise<void> {
  if (props.note.file_id) {
    await props.flush()
    await router.push({ path: '/files', query: { file: String(props.note.file_id) } })
  }
}

function stateLabel(): string {
  if (props.state === 'saving') return 'Saving…'
  if (props.state === 'error') return 'Not saved'
  if (props.state === 'conflict') return 'Changed elsewhere'
  if (props.dirty) return 'Edited'
  return props.state === 'saved' ? 'Saved' : ''
}
</script>

<template>
  <header class="p-note-head">
    <div class="p-note-head__bar">
      <span v-if="note.template" class="p-note-head__template">{{ note.template }}</span>
      <span v-if="note.archived_at" class="p-note-head__template is-archived">Archived</span>
      <span :key="savedAt" class="p-note-head__state" :class="[`is-${state}`, { 'is-flash': savedAt && state === 'saved' }]" aria-live="polite">{{ stateLabel() }}</span>

      <div class="p-note-head__modes" role="tablist" aria-label="View">
        <button v-for="item in MODES" :key="item.value" type="button" role="tab" :aria-selected="mode === item.value" :class="{ 'is-on': mode === item.value }" @click="mode = item.value">
          {{ item.label }}
        </button>
      </div>

      <PNoteExport :note="note" :flush="flush" />

      <button v-if="note.file_id" type="button" class="p-note-head__icon" aria-label="Show in Files" title="Show in Files" @click="showFile">
        <PIcon name="folder" :size="14" />
      </button>

      <button type="button" class="p-note-head__icon" :class="{ 'is-on': note.pinned }" :aria-pressed="note.pinned" :aria-label="note.pinned ? 'Unpin' : 'Pin'" :title="note.pinned ? 'Unpin' : 'Pin'" @click="pin">
        <PIcon name="star" :size="14" />
      </button>

      <template v-if="confirming">
        <span class="p-note-head__confirm">Delete this note and its revisions?</span>
        <button type="button" class="p-note-head__text" @click="confirming = false">Keep</button>
        <button type="button" class="p-note-head__danger" @click="notes.remove(note.id)">Delete</button>
      </template>

      <template v-else>
        <button type="button" class="p-note-head__text" @click="notes.setArchived(note.id, !note.archived_at)">{{ note.archived_at ? 'Restore' : 'Archive' }}</button>
        <button type="button" class="p-note-head__text" @click="confirming = true">Delete</button>
      </template>

      <button type="button" class="p-note-head__icon" :class="{ 'is-on': rail }" :aria-pressed="rail" aria-label="Links and history" title="Links and history" @click="rail = !rail">
        <PIcon name="inspector" :size="14" />
      </button>
    </div>

    <input v-model="title" class="p-note-head__title" type="text" maxlength="200" placeholder="Untitled" aria-label="Title" spellcheck="true" />
  </header>
</template>

<style scoped>
.p-note-head__state.is-flash {
  animation: p-note-saved 1.1s var(--ease-out);
}

@keyframes p-note-saved {
  0% {
    color: var(--ok);
    transform: translateY(-1px);
  }

  100% {
    transform: none;
  }
}

.p-note-head {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.p-note-head__bar {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 30px;
}

.p-note-head__template {
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--fg-subtle);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-note-head__template.is-archived {
  color: var(--warn);
}

.p-note-head__state {
  margin-right: auto;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-note-head__state.is-error {
  color: var(--err);
}

.p-note-head__modes {
  display: flex;
  padding: 2px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-soft);
}

.p-note-head__modes button {
  height: 24px;
  padding: 0 10px;
  border-radius: 5px;
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-subtle);
}

.p-note-head__modes button.is-on {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-note-head__icon,
.p-note-head__text,
.p-note-head__danger {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 28px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-note-head__icon:hover,
.p-note-head__text:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-note-head__icon.is-on {
  color: var(--accent);
}

.p-note-head__danger {
  color: var(--on-solid);
  background: var(--danger-solid);
}

.p-note-head__danger:hover {
  background: var(--danger-solid-hover);
}

.p-note-head__confirm {
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-note-head__title {
  width: 100%;
  padding: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-family: var(--font-display);
  font-size: 32px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: var(--fg);
}

.p-note-head__title::placeholder {
  color: var(--fg-faint);
}
</style>

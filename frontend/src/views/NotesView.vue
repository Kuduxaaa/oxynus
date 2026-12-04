<script setup lang="ts">
/**
 * Notes: the vault's research notebook. Markdown notes in folders, with
 * the vault's tags, references to any research object and backlinks,
 * autosaved revisions and portable export. `?note=` opens a note and
 * `?view=graph` shows the graph of notes and what they reference.
 */

import { computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PNoteEditor from '@/components/notes/PNoteEditor.vue'
import PNoteGraph from '@/components/notes/PNoteGraph.vue'
import PNotesSidebar from '@/components/notes/PNotesSidebar.vue'
import type { NoteTemplate } from '@/api/notesTypes'
import { useContextPart } from '@/composables/useWorkspaceContext'
import { outline, titledItem } from '@/utils/agent/contextParts'
import { maskText } from '@/utils/secrets'
import { useAnnotationsStore } from '@/stores/annotations'
import { useNoteFoldersStore } from '@/stores/noteFolders'
import { useNotesStore } from '@/stores/notes'

const route = useRoute()
const router = useRouter()
const notes = useNotesStore()
const folders = useNoteFoldersStore()
const annotations = useAnnotationsStore()

function openFromRoute(): void {
  const id = Number(route.query.note)

  if (Number.isInteger(id) && id > 0 && notes.active?.id !== id) {
    void notes.open(id)
  }
}

const graph = computed<boolean>(() => route.query.view === 'graph')

useContextPart('notes', () => {
  const note = notes.active

  return {
    page:    graph.value ? 'notes/graph' : 'notes',
    open:    note ? [{ kind: 'note', id: note.id }] : [],
    visible: { items: notes.notes.slice(0, 50).map((item) => titledItem('note', item.id, item.title)), total: notes.notes.length },
    state:   note ? { title: maskText(note.title), outline: outline(note.body) } : {},
  }
})

function closeGraph(): void {
  const { view: _view, ...query } = route.query

  void router.replace({ query })
}

function start(template: NoteTemplate | null): void {
  void notes.create(template ? { template: template.name } : { title: 'Untitled' })
}

onMounted(() => {
  void notes.load()
  void notes.loadTemplates()
  void folders.load()

  if (!annotations.tags.length) {
    void annotations.load()
  }

  openFromRoute()
})

watch(() => route.query.note, openFromRoute)
watch(() => notes.active?.id, (id, before) => graph.value && id !== before && id !== undefined && closeGraph())
</script>

<template>
  <PNotesSidebar />

  <PMainPanel>
    <PNoteGraph v-if="graph" @close="closeGraph" />

    <PNoteEditor v-else-if="notes.active" :key="notes.active.id" :note="notes.active" />

    <div v-else class="p-notes-empty">
      <h1>Research notes</h1>
      <p>Write down what you find as you go. Link requests, findings and targets with <code>[[</code>, and every linked object shows which notes mention it.</p>

      <div class="p-notes-empty__grid">
        <button type="button" class="p-notes-empty__card" @click="start(null)">
          <strong>Blank note</strong>
          <span>Start from an empty page.</span>
        </button>
        <button v-for="template in notes.templates" :key="template.name" type="button" class="p-notes-empty__card" @click="start(template)">
          <strong>{{ template.title.replace(" {date}", "") }}</strong>
          <span>{{ template.description }}</span>
        </button>
      </div>
    </div>
  </PMainPanel>
</template>

<style scoped>
.p-notes-empty {
  flex: 1;
  min-height: 0;
  overflow: auto;
  width: 100%;
  max-width: 760px;
  margin: 0 auto;
  padding: 72px 40px;
  animation: p-notes-in var(--dur-slow) var(--ease-out);
}

.p-notes-empty h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.025em;
}

.p-notes-empty p {
  margin: 10px 0 0;
  max-width: 560px;
  font-size: 14px;
  line-height: 1.65;
  color: var(--fg-subtle);
}

.p-notes-empty code {
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--fg);
}

.p-notes-empty__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 10px;
  margin-top: 32px;
}

.p-notes-empty__card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 16px;
  border-radius: var(--r-4);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line), inset 0 1px 0 var(--sheen);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease);
}

.p-notes-empty__card:hover {
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-notes-empty__card strong {
  font-size: 13.5px;
  color: var(--fg);
}

.p-notes-empty__card span {
  font-size: 12px;
  line-height: 1.5;
  color: var(--fg-faint);
}

@keyframes p-notes-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
}

@media (max-width: 639.98px) {
  .p-notes-empty {
    padding-left: 14px;
    padding-right: 14px;
  }
}
</style>

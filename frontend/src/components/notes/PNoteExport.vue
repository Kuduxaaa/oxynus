<script setup lang="ts">
/**
 * Export the note, or every note, as portable Markdown under the export
 * redaction policy: masked is always offered, as written only when the
 * policy allows it. The export is probed first so a refusal shows as a
 * message instead of a broken download.
 */

import { computed, onMounted, ref } from 'vue'
import { API_BASE, probe } from '@/api/http'
import type { Note } from '@/api/notesTypes'
import { useRedactionStore } from '@/stores/redaction'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

interface Props {
  note: Note
}

const props = defineProps<Props>()

const redaction = useRedactionStore()
const vaults = useVaultsStore()
const ui = useUiStore()

const busy = ref<boolean>(false)

const canReveal = computed<boolean>(() => (redaction.policy?.export.mode ?? 'redact') !== 'redact')

function exportUrl(all: boolean, reveal: boolean): string {
  const path = all ? `${API_BASE}/vaults/${vaults.activeId}/notes/export` : `${API_BASE}/vaults/${vaults.activeId}/notes/${props.note.id}/export`

  return `${path}?portable=true&reveal=${reveal}`
}

async function run(all: boolean, reveal: boolean): Promise<void> {
  if (vaults.activeId === null || busy.value) {
    return
  }

  const url = exportUrl(all, reveal)

  busy.value = true

  try {
    const headers = await probe(url)
    const masked = headers.get('x-phantom-redacted') === 'true'
    const link = document.createElement('a')

    link.href = url
    link.download = ''
    link.rel = 'noopener'
    link.click()

    ui.notify(`${all ? 'Exporting every note' : `Exporting ${props.note.title}`}${masked ? ', credentials masked' : ''}`)
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
  }
}

onMounted(() => void redaction.ensure())
</script>

<template>
  <section class="p-note-export">
    <h2>Export</h2>
    <div class="p-note-export__row">
      <button type="button" :disabled="busy" @click="run(false, false)">This note</button>
      <button type="button" :disabled="busy" @click="run(true, false)">All notes (zip)</button>
    </div>
    <div v-if="canReveal" class="p-note-export__row">
      <button type="button" class="is-quiet" :disabled="busy" @click="run(false, true)">This note as written</button>
    </div>
    <p>Portable Markdown: links become their text, no ids. Credentials are masked{{ canReveal ? ' unless you export as written' : ' (Settings › Privacy)' }}.</p>
  </section>
</template>

<style scoped>
.p-note-export__row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}

.p-note-export button {
  height: 28px;
  padding: 0 10px;
  border-radius: var(--r-2);
  font-size: 12px;
  font-weight: 600;
  color: var(--fg);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-note-export button.is-quiet {
  font-weight: 500;
  color: var(--fg-subtle);
}

.p-note-export button:hover:not(:disabled) {
  background: var(--hover);
}

.p-note-export p {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--fg-faint);
}
</style>

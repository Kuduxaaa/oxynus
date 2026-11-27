<script setup lang="ts">
/**
 * Export menu in the note header: this note as Markdown, an HTML page or
 * a PDF (print dialog), or every note as a zip, under the export
 * redaction policy (see `useNoteExport`).
 */

import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { Note } from '@/api/notesTypes'
import { useNoteExport } from '@/composables/useNoteExport'

interface Props {
  note:  Note
  flush: () => Promise<void>
}

const props = defineProps<Props>()

const exporter = useNoteExport()
</script>

<template>
  <DropdownMenu @update:open="(open) => open && exporter.ensurePolicy()">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-note-export" :disabled="exporter.busy.value" aria-label="Export note">
        <PIcon name="external" :size="13" />
        Export
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" :side-offset="6" class="w-60">
      <DropdownMenuLabel class="p-note-export__label">This note</DropdownMenuLabel>
      <DropdownMenuItem @select="exporter.run('markdown', props.note, props.flush)">Markdown (.md)</DropdownMenuItem>
      <DropdownMenuItem @select="exporter.run('html', props.note, props.flush)">HTML page (.html)</DropdownMenuItem>
      <DropdownMenuItem @select="exporter.run('pdf', props.note, props.flush)">PDF (print dialog)</DropdownMenuItem>

      <DropdownMenuSeparator class="bg-hair" />
      <DropdownMenuItem @select="exporter.run('zip', null, props.flush)">All notes (.zip)</DropdownMenuItem>

      <DropdownMenuSeparator class="bg-hair" />
      <DropdownMenuCheckboxItem v-if="exporter.canReveal.value" v-model="exporter.reveal.value" @select.prevent>Include credentials</DropdownMenuCheckboxItem>
      <p v-else class="p-note-export__hint">Credentials are masked in exports (Settings › Privacy).</p>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-note-export {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 10px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--fg-muted);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-note-export:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}

.p-note-export__label {
  font-size: 11px;
  font-weight: 600;
  color: var(--fg-faint);
}

.p-note-export__hint {
  margin: 0;
  padding: 6px 8px 4px;
  font-size: 11.5px;
  line-height: 1.45;
  color: var(--fg-faint);
}
</style>

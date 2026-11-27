<script setup lang="ts">
/**
 * Export the open note as Markdown, an HTML page or a PDF (through the
 * browser's print dialog), or every note as a zip. Exports follow the
 * export redaction policy: credentials are masked unless the policy
 * allows including them and the user ticks the option. HTML and PDF are
 * rendered from the backend's Markdown export, so the policy applies to
 * every format.
 */

import { computed, ref } from 'vue'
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
import { API_BASE, fetchText, probe } from '@/api/http'
import type { Note } from '@/api/notesTypes'
import { useRedactionStore } from '@/stores/redaction'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { noteHtmlDocument, withoutFrontMatter } from '@/utils/notes/exportHtml'

interface Props {
  note:  Note
  flush: () => Promise<void>
}

const props = defineProps<Props>()

const redaction = useRedactionStore()
const vaults = useVaultsStore()
const ui = useUiStore()

const reveal = ref<boolean>(false)
const busy = ref<boolean>(false)

const canReveal = computed<boolean>(() => (redaction.policy?.export.mode ?? 'redact') !== 'redact')

function url(all: boolean): string {
  const base = `${API_BASE}/vaults/${vaults.activeId}/notes`

  return `${all ? `${base}/export` : `${base}/${props.note.id}/export`}?portable=true&reveal=${reveal.value && canReveal.value}`
}

function fileStem(): string {
  return props.note.title.trim().replace(/[^\p{L}\p{N}._-]+/gu, '-').replace(/^-+|-+$/g, '').slice(0, 80) || 'note'
}

function meta(): string {
  return `${vaults.active?.name ?? 'Phantom'} · exported ${new Date().toLocaleDateString()}`
}

async function run(action: () => Promise<void>): Promise<void> {
  if (vaults.activeId === null || busy.value) {
    return
  }

  busy.value = true

  try {
    await props.flush()
    await action()
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
  }
}

function linkDownload(href: string, name = ''): void {
  const link = document.createElement('a')

  link.href = href
  link.download = name
  link.rel = 'noopener'
  link.click()
}

async function markdown(all: boolean): Promise<void> {
  const headers = await probe(url(all))

  linkDownload(url(all))
  ui.notify(`${all ? 'Exporting every note' : 'Exporting Markdown'}${headers.get('x-phantom-redacted') === 'true' ? ', credentials masked' : ''}`)
}

async function htmlDocument(): Promise<string> {
  const { text } = await fetchText(url(false))

  return noteHtmlDocument(props.note.title, withoutFrontMatter(text), meta())
}

async function html(): Promise<void> {
  const blob = new Blob([await htmlDocument()], { type: 'text/html;charset=utf-8' })
  const href = URL.createObjectURL(blob)

  linkDownload(href, `${fileStem()}.html`)
  window.setTimeout(() => URL.revokeObjectURL(href), 10_000)
  ui.notify('Exporting HTML')
}

/**
 * Print the rendered note from a hidden frame; the browser's print
 * dialog saves it as PDF. The frame is sandboxed without scripts.
 */
async function pdf(): Promise<void> {
  const frame = document.createElement('iframe')

  frame.setAttribute('sandbox', 'allow-modals allow-same-origin')
  frame.style.cssText = 'position:fixed;width:0;height:0;border:0;opacity:0'
  frame.srcdoc = await htmlDocument()
  frame.addEventListener('load', () => {
    frame.contentWindow?.print()
    window.setTimeout(() => frame.remove(), 60_000)
  }, { once: true })

  document.body.appendChild(frame)
}
</script>

<template>
  <DropdownMenu @update:open="(open) => open && redaction.ensure()">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-note-export" :disabled="busy" aria-label="Export note">
        <PIcon name="external" :size="13" />
        Export
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" :side-offset="6" class="w-60">
      <DropdownMenuLabel class="p-note-export__label">This note</DropdownMenuLabel>
      <DropdownMenuItem @select="run(() => markdown(false))">Markdown (.md)</DropdownMenuItem>
      <DropdownMenuItem @select="run(html)">HTML page (.html)</DropdownMenuItem>
      <DropdownMenuItem @select="run(pdf)">PDF (print dialog)</DropdownMenuItem>

      <DropdownMenuSeparator class="bg-hair" />
      <DropdownMenuItem @select="run(() => markdown(true))">All notes (.zip)</DropdownMenuItem>

      <DropdownMenuSeparator class="bg-hair" />
      <DropdownMenuCheckboxItem v-if="canReveal" v-model="reveal" @select.prevent>Include credentials</DropdownMenuCheckboxItem>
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

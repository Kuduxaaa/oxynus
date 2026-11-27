/**
 * Export a note as Markdown, an HTML page or a PDF (through the browser's
 * print dialog), or every note as a zip, under the export redaction
 * policy. HTML and PDF are rendered from the backend's Markdown export so
 * the policy applies to every format. Shared by the header menu and the
 * note list's context menu.
 */

import { computed, ref } from 'vue'
import { API_BASE, fetchText, probe } from '@/api/http'
import type { NoteSummary } from '@/api/notesTypes'
import { useRedactionStore } from '@/stores/redaction'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { noteHtmlDocument, withoutFrontMatter } from '@/utils/notes/exportHtml'

export type NoteExportFormat = 'markdown' | 'html' | 'pdf' | 'zip'

export function useNoteExport() {
  const redaction = useRedactionStore()
  const vaults = useVaultsStore()
  const ui = useUiStore()

  const reveal = ref<boolean>(false)
  const busy = ref<boolean>(false)

  const canReveal = computed<boolean>(() => (redaction.policy?.export.mode ?? 'redact') !== 'redact')

  function url(note: NoteSummary | null): string {
    const path = note ? `${API_BASE}/vaults/${vaults.activeId}/notes/${note.id}/export` : `${API_BASE}/vaults/${vaults.activeId}/notes/export`

    return `${path}?portable=true&reveal=${reveal.value && canReveal.value}`
  }

  function stem(note: NoteSummary): string {
    return note.title.trim().replace(/[^\p{L}\p{N}._-]+/gu, '-').replace(/^-+|-+$/g, '').slice(0, 80) || 'note'
  }

  function download(href: string, name = ''): void {
    const link = document.createElement('a')

    link.href = href
    link.download = name
    link.rel = 'noopener'
    link.click()
  }

  async function htmlDocument(note: NoteSummary): Promise<string> {
    const { text } = await fetchText(url(note))
    const meta = `${vaults.active?.name ?? 'Phantom'} · exported ${new Date().toLocaleDateString()}`

    return noteHtmlDocument(note.title, withoutFrontMatter(text), meta)
  }

  async function markdown(note: NoteSummary | null): Promise<void> {
    const headers = await probe(url(note))

    download(url(note))
    ui.notify(`${note ? 'Exporting Markdown' : 'Exporting every note'}${headers.get('x-phantom-redacted') === 'true' ? ', credentials masked' : ''}`)
  }

  async function html(note: NoteSummary): Promise<void> {
    const href = URL.createObjectURL(new Blob([await htmlDocument(note)], { type: 'text/html;charset=utf-8' }))

    download(href, `${stem(note)}.html`)
    window.setTimeout(() => URL.revokeObjectURL(href), 10_000)
    ui.notify('Exporting HTML')
  }

  /**
   * Print the rendered note from a hidden, script-free frame; the print
   * dialog saves it as PDF.
   */
  async function pdf(note: NoteSummary): Promise<void> {
    const frame = document.createElement('iframe')

    frame.setAttribute('sandbox', 'allow-modals allow-same-origin')
    frame.style.cssText = 'position:fixed;width:0;height:0;border:0;opacity:0'
    frame.srcdoc = await htmlDocument(note)
    frame.addEventListener('load', () => {
      frame.contentWindow?.print()
      window.setTimeout(() => frame.remove(), 60_000)
    }, { once: true })

    document.body.appendChild(frame)
  }

  /**
   * Run one export; `flush` saves pending edits first.
   */
  async function run(format: NoteExportFormat, note: NoteSummary | null, flush?: () => Promise<void>): Promise<void> {
    if (vaults.activeId === null || busy.value) {
      return
    }

    busy.value = true

    try {
      await flush?.()

      if (format === 'zip' || !note) {
        await markdown(null)
      } else if (format === 'markdown') {
        await markdown(note)
      } else if (format === 'html') {
        await html(note)
      } else {
        await pdf(note)
      }
    } catch (error) {
      ui.fail(error)
    } finally {
      busy.value = false
    }
  }

  return { reveal, busy, canReveal, run, ensurePolicy: () => redaction.ensure() }
}

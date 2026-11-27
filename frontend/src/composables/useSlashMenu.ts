/**
 * State of the `/` block menu for the note editor: whether it is open,
 * the matching commands, the highlighted one, and keyboard handling.
 * The editor reports its caret with `track`; `onKey` returns true when
 * the menu used the key.
 */

import { computed, ref } from 'vue'
import type { EditorView } from '@codemirror/view'
import { matchSlash, slashQueryAt, type SlashCommand } from '@/utils/notes/live/commands'

export function useSlashMenu() {
  const query = ref<{ from: number; to: number; text: string } | null>(null)
  const highlighted = ref<number>(0)
  const dismissed = ref<boolean>(false)

  const commands = computed<SlashCommand[]>(() => (query.value ? matchSlash(query.value.text) : []))
  const open = computed<boolean>(() => query.value !== null && !dismissed.value)

  let view: EditorView | null = null

  function track(next: EditorView): void {
    view = next

    const head = next.state.selection.main.head
    const line = next.state.doc.lineAt(head)
    const found = next.hasFocus && next.state.selection.main.empty ? slashQueryAt(line.text, head - line.from) : null
    const value = found ? { from: line.from + found.offset, to: head, text: found.query } : null

    if (JSON.stringify(value) !== JSON.stringify(query.value)) {
      if (!value || !query.value || value.from !== query.value.from) {
        dismissed.value = false
      }

      query.value = value
      highlighted.value = 0
    }
  }

  function choose(command: SlashCommand): void {
    if (view && query.value) {
      command.run(view, query.value.from, query.value.to)
      query.value = null
    }
  }

  function onKey(event: KeyboardEvent): boolean {
    if (!open.value) {
      return false
    }

    if (event.key === 'Escape') {
      dismissed.value = true

      return true
    }

    if (!commands.value.length) {
      return false
    }

    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      highlighted.value = (highlighted.value + (event.key === 'ArrowDown' ? 1 : -1) + commands.value.length) % commands.value.length

      return true
    }

    if (event.key === 'Enter' || event.key === 'Tab') {
      choose(commands.value[highlighted.value]!)

      return true
    }

    return false
  }

  return { open, commands, highlighted, track, choose, onKey, close: () => (dismissed.value = true) }
}

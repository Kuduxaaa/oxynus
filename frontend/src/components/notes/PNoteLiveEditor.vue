<script setup lang="ts">
/**
 * The note's writing surface: Markdown that renders as you type (live),
 * or the plain source. Typing `[[` opens suggestions at the caret; arrow
 * keys move through them, Enter or Tab inserts one, Escape closes them.
 * Reference chips open their object.
 */

import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { EditorView } from '@codemirror/view'
import type { NoteLink } from '@/api/notesTypes'
import { useLinkSuggestions, type LinkSuggestion } from '@/composables/useLinkSuggestions'
import { createNoteEditor, type EditMode, type NoteEditor } from '@/utils/notes/live/editor'
import type { RefLabels } from '@/utils/notes/live/refs'
import { formatRef, linkQueryAt, type LinkQuery } from '@/utils/notes/links'
import PNoteSuggest from './PNoteSuggest.vue'

interface Props {
  noteId: number | null
  mode:   EditMode
  links:  NoteLink[]
}

const props = defineProps<Props>()

const body = defineModel<string>({ required: true })

const emit = defineEmits<{
  open: [kind: string, id: number]
}>()

const host = ref<HTMLElement | null>(null)
const context = ref<LinkQuery | null>(null)
const highlighted = ref<number>(0)
const dismissed = ref<boolean>(false)
const caret = ref<{ left: number; top: number }>({ left: 0, top: 0 })

const noteId = computed<number | null>(() => props.noteId)
const { items, loading } = useLinkSuggestions(context, noteId)
const open = computed<boolean>(() => context.value !== null && !dismissed.value)

let editor: NoteEditor | null = null

function labels(): RefLabels {
  return new Map(props.links.map((link) => [`${link.kind}:${link.id}`, { label: link.alias ?? link.label, exists: link.exists }]))
}

/**
 * Follow the caret: the reference being typed and where to draw the
 * suggestions.
 */
function track(view: EditorView): void {
  const position = view.state.selection.main.head
  const next = view.hasFocus ? linkQueryAt(view.state.doc.toString(), position) : null

  if (JSON.stringify(next) !== JSON.stringify(context.value)) {
    context.value = next
    highlighted.value = 0
    dismissed.value = false
  }

  const coords = next ? view.coordsAtPos(position) : null
  const frame = host.value?.getBoundingClientRect()

  if (coords && frame) {
    caret.value = { left: Math.max(0, coords.left - frame.left - 12), top: coords.bottom - frame.top + 6 }
  }
}

function choose(item: LinkSuggestion): void {
  const view = editor?.view
  const current = context.value

  if (!view || !current || !item.kind) {
    return
  }

  const head = view.state.selection.main.head
  const insert = item.id === null ? `[[${item.kind}:` : formatRef(item.kind, item.id)
  const rest = view.state.sliceDoc(head, head + 220).match(/^[^\s\]]*\]\]/)?.[0].length ?? 0

  view.dispatch({ changes: { from: current.start, to: head + rest, insert }, selection: { anchor: current.start + insert.length } })
  view.focus()
}

/**
 * Keys for the suggestions, caught before the editor sees them.
 */
function onKey(event: KeyboardEvent): void {
  if (!open.value || !items.value.length) {
    return
  }

  const handled = ['ArrowDown', 'ArrowUp', 'Enter', 'Tab', 'Escape'].includes(event.key)

  if (!handled) {
    return
  }

  event.preventDefault()
  event.stopPropagation()

  if (event.key === 'Escape') {
    dismissed.value = true
  } else if (event.key === 'Enter' || event.key === 'Tab') {
    choose(items.value[highlighted.value]!)
  } else {
    highlighted.value = (highlighted.value + (event.key === 'ArrowDown' ? 1 : -1) + items.value.length) % items.value.length
  }
}

onMounted(() => {
  editor = createNoteEditor(host.value!, {
    doc:         body.value,
    mode:        props.mode,
    placeholder: 'Write…  Type [[ to link a request, finding, target or note.',
    onChange:    (text) => (body.value = text),
    onCaret:     track,
    onOpenRef:   (kind, id) => emit('open', kind, id),
  })

  editor.setLabels(labels())
})

watch(body, (text) => editor?.setDoc(text))
watch(() => props.mode, (mode) => editor?.setMode(mode))
watch(() => props.links, () => editor?.setLabels(labels()), { deep: true })
watch(() => props.noteId, () => {
  context.value = null
  editor?.view.dispatch({ selection: { anchor: 0 } })
})

onBeforeUnmount(() => editor?.destroy())

defineExpose({ focus: () => editor?.view.focus() })
</script>

<template>
  <div class="p-live" @keydown.capture="onKey" @focusout="dismissed = true">
    <div ref="host" class="p-live__host" />

    <PNoteSuggest
      v-if="open"
      class="p-live__suggest"
      :style="{ left: `${caret.left}px`, top: `${caret.top}px` }"
      :items="items"
      :loading="loading"
      :highlighted="highlighted"
      @choose="choose"
      @hover="(index) => (highlighted = index)"
    />
  </div>
</template>

<style scoped>
.p-live {
  position: relative;
}

.p-live__host {
  min-height: 320px;
}
</style>

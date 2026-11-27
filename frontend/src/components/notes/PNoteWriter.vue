<script setup lang="ts">
/**
 * The writing surface: a plain textarea that grows with the text, set in
 * the reading font, with suggestions for the reference being typed after
 * `[[`. Arrow keys move through suggestions, Enter or Tab inserts one,
 * Escape closes them; choosing a kind continues with `[[kind:`.
 */

import { computed, nextTick, ref, watch } from 'vue'
import { useLinkSuggestions, type LinkSuggestion } from '@/composables/useLinkSuggestions'
import { formatRef, linkQueryAt, type LinkQuery } from '@/utils/notes/links'
import PNoteSuggest from './PNoteSuggest.vue'

interface Props {
  noteId:      number | null
  placeholder?: string
}

const props = withDefaults(defineProps<Props>(), {
  placeholder: 'Write…  Type [[ to link a request, finding, target or note.',
})

const body = defineModel<string>({ required: true })

const area = ref<HTMLTextAreaElement | null>(null)
const context = ref<LinkQuery | null>(null)
const highlighted = ref<number>(0)
const dismissed = ref<boolean>(false)

const noteId = computed<number | null>(() => props.noteId)
const { items, loading } = useLinkSuggestions(context, noteId)

const open = computed<boolean>(() => context.value !== null && !dismissed.value)

function grow(): void {
  const element = area.value

  if (element) {
    element.style.height = 'auto'
    element.style.height = `${Math.max(element.scrollHeight, 320)}px`
  }
}

function track(): void {
  const element = area.value

  if (!element) {
    return
  }

  const next = linkQueryAt(element.value, element.selectionStart ?? 0)

  if (JSON.stringify(next) !== JSON.stringify(context.value)) {
    context.value = next
    highlighted.value = 0
    dismissed.value = false
  }
}

async function choose(item: LinkSuggestion): Promise<void> {
  const element = area.value
  const current = context.value

  if (!element || !current || !item.kind) {
    return
  }

  const caret = element.selectionStart ?? 0
  const insert = item.id === null ? `[[${item.kind}:` : formatRef(item.kind, item.id)
  const after = body.value.slice(caret).replace(/^[^\s\]]*\]\]/, '')

  body.value = `${body.value.slice(0, current.start)}${insert}${after}`

  await nextTick()

  const position = current.start + insert.length

  element.focus()
  element.setSelectionRange(position, position)
  track()
}

function onKey(event: KeyboardEvent): void {
  if (!open.value || !items.value.length) {
    return
  }

  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()
    highlighted.value = (highlighted.value + (event.key === 'ArrowDown' ? 1 : -1) + items.value.length) % items.value.length
  } else if (event.key === 'Enter' || event.key === 'Tab') {
    event.preventDefault()
    void choose(items.value[highlighted.value]!)
  } else if (event.key === 'Escape') {
    event.preventDefault()
    event.stopPropagation()
    dismissed.value = true
  }
}

watch(body, () => void nextTick(grow), { immediate: true })

defineExpose({ focus: () => area.value?.focus() })
</script>

<template>
  <div class="p-writer">
    <textarea
      ref="area"
      v-model="body"
      class="p-writer__area"
      :placeholder="placeholder"
      spellcheck="true"
      aria-label="Note text"
      @input="track"
      @click="track"
      @keyup="(event) => !['ArrowDown', 'ArrowUp', 'Enter', 'Tab', 'Escape'].includes(event.key) && track()"
      @keydown="onKey"
      @blur="dismissed = true"
    />

    <PNoteSuggest v-if="open" :items="items" :loading="loading" :highlighted="highlighted" @choose="choose" @hover="(index) => (highlighted = index)" />
  </div>
</template>

<style scoped>
.p-writer {
  position: relative;
}

.p-writer__area {
  display: block;
  width: 100%;
  min-height: 320px;
  padding: 0;
  border: 0;
  outline: none;
  resize: none;
  overflow: hidden;
  background: transparent;
  font-family: var(--font-mono);
  font-size: 13.5px;
  line-height: 1.75;
  color: var(--fg);
  caret-color: var(--accent);
}

.p-writer__area::placeholder {
  color: var(--fg-faint);
}
</style>

<script setup lang="ts">
/**
 * The note preview: Markdown blocks rendered as elements, never as HTML.
 * Task items are checkboxes that report their source line, so the
 * editor can flip them in the body; code keeps its text exactly.
 */

import type { NoteLink } from '@/api/notesTypes'
import type { Block } from '@/utils/notes/markdown'
import { maskText } from '@/utils/secrets'
import PNoteInline from './PNoteInline.vue'

interface Props {
  blocks:   Block[]
  reveal:   boolean
  links:    Map<string, NoteLink>
  readonly?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  readonly: false,
})

const emit = defineEmits<{ toggle: [line: number] }>()

function shown(text: string): string {
  return props.reveal ? text : maskText(text)
}
</script>

<template>
  <template v-for="(block, index) in blocks" :key="index">
    <component :is="`h${Math.min(block.level + 1, 6)}`" v-if="block.type === 'heading'" class="p-md__heading" :class="`is-h${block.level}`">
      <PNoteInline :nodes="block.inline" :reveal="reveal" :links="links" />
    </component>

    <p v-else-if="block.type === 'paragraph'" class="p-md__p"><PNoteInline :nodes="block.inline" :reveal="reveal" :links="links" /></p>

    <component :is="block.ordered ? 'ol' : 'ul'" v-else-if="block.type === 'list'" class="p-md__list">
      <li v-for="item in block.items" :key="item.line" :class="{ 'is-task': item.task !== null, 'is-done': item.task === true }">
        <label v-if="item.task !== null" class="p-md__task">
          <input type="checkbox" :checked="item.task" :disabled="readonly" @change="emit('toggle', item.line)" />
          <span><PNoteInline :nodes="item.inline" :reveal="reveal" :links="links" /></span>
        </label>
        <PNoteInline v-else :nodes="item.inline" :reveal="reveal" :links="links" />
      </li>
    </component>

    <pre v-else-if="block.type === 'code'" class="p-md__code" :data-lang="block.lang || undefined"><code>{{ shown(block.text) }}</code></pre>

    <blockquote v-else-if="block.type === 'quote'" class="p-md__quote">
      <PNoteMarkdown :blocks="block.blocks" :reveal="reveal" :links="links" :readonly="readonly" @toggle="(line) => emit('toggle', line)" />
    </blockquote>

    <hr v-else-if="block.type === 'rule'" class="p-md__rule" />
  </template>
</template>

<style scoped>
.p-md__heading {
  margin: 1.6em 0 0.5em;
  font-family: var(--font-display);
  font-weight: 650;
  letter-spacing: -0.015em;
  line-height: 1.25;
  color: var(--fg);
}

.p-md__heading.is-h1 { font-size: 1.55em; }
.p-md__heading.is-h2 { font-size: 1.28em; }
.p-md__heading.is-h3 { font-size: 1.1em; }
.p-md__heading.is-h4,
.p-md__heading.is-h5,
.p-md__heading.is-h6 { font-size: 1em; color: var(--fg-muted); }

.p-md__p {
  margin: 0.7em 0;
  white-space: pre-line;
}

.p-md__list {
  margin: 0.6em 0;
  padding-left: 1.4em;
}

.p-md__list li {
  margin: 0.25em 0;
}

.p-md__list li.is-task {
  list-style: none;
  margin-left: -1.4em;
}

.p-md__task {
  display: flex;
  align-items: baseline;
  gap: 10px;
  cursor: pointer;
}

.p-md__task input {
  position: relative;
  top: 2px;
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  accent-color: var(--accent);
  cursor: pointer;
}

.p-md__list li.is-done > .p-md__task > span {
  color: var(--fg-faint);
  text-decoration: line-through;
  text-decoration-color: var(--fg-faint);
}

.p-md__code {
  margin: 0.9em 0;
  padding: 12px 14px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 0.86em;
  line-height: 1.6;
  color: var(--fg-muted);
}

.p-md__quote {
  margin: 0.9em 0;
  padding: 2px 0 2px 16px;
  box-shadow: inset 2px 0 0 color-mix(in srgb, var(--accent) 55%, transparent);
  color: var(--fg-muted);
}

.p-md__rule {
  margin: 1.6em 0;
  border: 0;
  height: 1px;
  background: var(--line);
}
</style>

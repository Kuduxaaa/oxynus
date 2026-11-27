<script setup lang="ts">
/**
 * Bookmark, tags and note of the selected request, under its summary.
 *
 * Tags show as chips that can be removed in place; "Tag" opens the tag
 * popover (also opened by `T`, bound through `tagsOpen`). The note is a
 * plain Markdown field that saves itself shortly after typing stops, up
 * to 4,000 characters; `noteFocus` changes when "Note…" is chosen in the
 * row menu, which opens and focuses it.
 */

import { computed, nextTick, ref, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PTagChip from '@/components/annotations/PTagChip.vue'
import PTagPopover from '@/components/annotations/PTagPopover.vue'
import { NOTE_LIMIT, useNoteDraft } from '@/composables/useNoteDraft'
import { useAnnotationsStore } from '@/stores/annotations'
import { useUiStore } from '@/stores/ui'
import type { ProxyEntry } from '@/types'

interface Props {
  request:   ProxyEntry
  note:      string | null | undefined
  loaded:    boolean
  noteFocus: number
}

const props = defineProps<Props>()

const tagsOpen = defineModel<boolean>('tagsOpen', { default: false })

const annotations = useAnnotationsStore()
const ui = useUiStore()

const field = ref<HTMLTextAreaElement | null>(null)
const writing = ref<boolean>(false)

const flowId = computed<number | null>(() => (props.loaded ? props.request.id : null))
const stored = computed(() => props.note)

const { draft, state, edit } = useNoteDraft(flowId, stored)

const tags = computed(() => props.request.tag_ids.map((id) => annotations.tagById.get(id)).filter((tag) => tag !== undefined))
const showNote = computed<boolean>(() => writing.value || Boolean(draft.value))

const STATE_LABEL = { idle: '', saving: 'Saving…', saved: 'Saved', error: 'Not saved' } as const

watch(() => props.request.id, () => (writing.value = false))

watch(
  () => props.noteFocus,
  async () => {
    writing.value = true
    await nextTick()
    field.value?.focus()
  },
)

function toggleStar(): void {
  annotations.bookmark([props.request.id], !props.request.bookmarked).catch(ui.fail)
}

function removeTag(id: number): void {
  annotations.retag([props.request.id], [], [id]).catch(ui.fail)
}

function grow(event: Event): void {
  const target = event.target as HTMLTextAreaElement

  edit(target.value)
  target.style.height = 'auto'
  target.style.height = `${Math.min(target.scrollHeight, 220)}px`
}
</script>

<template>
  <section class="p-annot">
    <div class="p-annot__row">
      <button
        type="button"
        class="p-annot__star"
        :class="{ 'is-on': request.bookmarked }"
        :aria-pressed="request.bookmarked"
        :title="request.bookmarked ? 'Remove bookmark (B)' : 'Bookmark (B)'"
        @click="toggleStar"
      >
        <PIcon name="star" :size="14" />
      </button>

      <TransitionGroup name="p-annot__tag" tag="div" class="p-annot__tags">
        <PTagChip v-for="tag in tags" :key="tag!.id" :name="tag!.name" :color="tag!.color" removable @remove="removeTag(tag!.id)" />
      </TransitionGroup>

      <PTagPopover v-model:open="tagsOpen" :targets="[request]">
        <button type="button" class="p-annot__add" title="Tags (T)">
          <PIcon name="tag" :size="12" />
          {{ tags.length ? '' : 'Tag' }}
        </button>
      </PTagPopover>

      <button v-if="!showNote" type="button" class="p-annot__add" :disabled="!loaded" @click="writing = true; $nextTick(() => field?.focus())">
        <PIcon name="note" :size="12" />
        Note
      </button>
    </div>

    <div v-if="showNote" class="p-annot__note">
      <textarea
        ref="field"
        :value="draft"
        :maxlength="NOTE_LIMIT"
        rows="2"
        placeholder="What is interesting here? Markdown is fine."
        spellcheck="true"
        aria-label="Note"
        @input="grow"
        @blur="!draft && (writing = false)"
      />
      <div class="p-annot__meta">
        <span :class="`is-${state}`">{{ STATE_LABEL[state] }}</span>
        <span v-if="draft.length > NOTE_LIMIT * 0.8">{{ draft.length.toLocaleString() }} / {{ NOTE_LIMIT.toLocaleString() }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.p-annot {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 0 18px 12px;
}

.p-annot__row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  min-height: 26px;
}

.p-annot__star {
  display: inline-flex;
  padding: 5px;
  margin-left: -5px;
  border-radius: var(--r-1);
  color: var(--fg-faint);
  transition: color var(--dur-fast) var(--ease), background-color var(--dur-fast) var(--ease), transform var(--dur-fast) var(--ease-out);
}

.p-annot__star:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-annot__star:active {
  transform: scale(0.86);
}

.p-annot__star.is-on {
  color: #e6b450;
}

.p-annot__star.is-on :deep(path) {
  fill: currentColor;
}

.p-annot__tags {
  display: contents;
}

.p-annot__add {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 24px;
  padding: 0 8px;
  border-radius: 999px;
  font-size: 11.5px;
  color: var(--fg-faint);
  box-shadow: inset 0 0 0 1px var(--line);
  transition: color var(--dur-fast) var(--ease), box-shadow var(--dur-fast) var(--ease), background-color var(--dur-fast) var(--ease);
}

.p-annot__add:hover:not(:disabled),
.p-annot__add[data-state='open'] {
  color: var(--fg);
  background: var(--hover);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-annot__note {
  display: flex;
  flex-direction: column;
  gap: 4px;
  animation: p-annot-in var(--dur) var(--ease-out);
}

.p-annot__note textarea {
  width: 100%;
  min-height: 52px;
  padding: 9px 11px;
  border: 0;
  border-radius: var(--r-2);
  outline: none;
  resize: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-sans);
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--fg);
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-annot__note textarea:focus {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-annot__note textarea::placeholder {
  color: var(--fg-faint);
}

.p-annot__meta {
  display: flex;
  justify-content: space-between;
  min-height: 14px;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-annot__meta .is-error {
  color: var(--err);
}

.p-annot__tag-enter-from,
.p-annot__tag-leave-to {
  opacity: 0;
  transform: scale(0.9);
}

.p-annot__tag-leave-active {
  transition: opacity var(--dur-fast) var(--ease), transform var(--dur-fast) var(--ease);
}

@keyframes p-annot-in {
  from {
    opacity: 0;
    transform: translateY(-4px);
  }
}
</style>

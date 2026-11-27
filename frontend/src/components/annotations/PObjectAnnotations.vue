<script setup lang="ts">
/**
 * Bookmark, tags and note of one target or finding, the same research
 * annotations History has for captured requests.
 *
 * A tag chip opens History filtered to that tag; its tooltip says how
 * many objects in the vault carry it. The note is plain Markdown that
 * saves itself shortly after typing stops, up to 4,000 characters.
 */

import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import PTagChip from './PTagChip.vue'
import PTagPopover from './PTagPopover.vue'
import type { AnnotationKind, Tag } from '@/api/annotationTypes'
import { useObjectAnnotation } from '@/composables/useObjectAnnotation'
import { NOTE_LIMIT, useNoteDraft } from '@/composables/useNoteDraft'
import { useAnnotationsStore } from '@/stores/annotations'

interface Props {
  kind:     Exclude<AnnotationKind, 'flow'>
  objectId: number
}

const props = defineProps<Props>()

const STATE_LABEL = { idle: '', saving: 'Saving…', saved: 'Saved', error: 'Not saved' } as const

const annotations = useAnnotationsStore()
const router = useRouter()

const id = computed<number>(() => props.objectId)
const { state, loaded, apply, toggleBookmark, removeTag } = useObjectAnnotation(props.kind, id)

const draftId = computed<number | null>(() => (loaded.value ? props.objectId : null))
const storedNote = computed<string | null>(() => state.value.note)
const { draft, state: noteState, edit } = useNoteDraft(draftId, storedNote, props.kind)

const tagsOpen = ref<boolean>(false)
const field = ref<HTMLTextAreaElement | null>(null)

const tags = computed<Tag[]>(() => state.value.tag_ids.map((tagId) => annotations.tagById.get(tagId)).filter((tag): tag is Tag => tag !== undefined))
const target = computed(() => [{ id: props.objectId, tag_ids: state.value.tag_ids }])

function openTag(event: Event, tag: Tag): void {
  if ((event.target as HTMLElement).closest('button')) {
    return
  }

  void router.push({ path: '/proxy', query: { tag: String(tag.id) } })
}

function onInput(event: Event): void {
  const area = event.target as HTMLTextAreaElement

  edit(area.value)
  area.style.height = 'auto'
  area.style.height = `${Math.min(area.scrollHeight, 260)}px`
}
</script>

<template>
  <section class="p-objannot" :class="{ 'is-loading': !loaded }">
    <div class="p-objannot__row">
      <button
        type="button"
        class="p-objannot__star"
        :class="{ 'is-on': state.bookmarked }"
        :aria-pressed="state.bookmarked"
        :disabled="!loaded"
        :title="state.bookmarked ? 'Remove bookmark' : 'Bookmark'"
        @click="toggleBookmark"
      >
        <PIcon name="star" :size="15" />
      </button>

      <TransitionGroup name="p-objannot-tag" tag="div" class="p-objannot__tags">
        <span
          v-for="tag in tags"
          :key="tag.id"
          role="link"
          tabindex="0"
          class="p-objannot__chip"
          :title="`${tag.count.toLocaleString()} tagged in this vault · open in History`"
          @click="openTag($event, tag)"
          @keydown.enter="openTag($event, tag)"
        >
          <PTagChip :name="tag.name" :color="tag.color" removable @remove="removeTag(tag.id)" />
        </span>
      </TransitionGroup>

      <PTagPopover v-model:open="tagsOpen" :targets="target" :kind="kind" @changed="apply">
        <button type="button" class="p-objannot__add" :disabled="!loaded">
          <PIcon name="tag" :size="12" />
          {{ tags.length ? '' : 'Tag' }}
        </button>
      </PTagPopover>
    </div>

    <div class="p-objannot__note">
      <textarea
        ref="field"
        :value="draft"
        :maxlength="NOTE_LIMIT"
        :disabled="!loaded"
        rows="2"
        placeholder="Your notes: hypotheses, what you tried, what to check next. Markdown is fine."
        spellcheck="true"
        aria-label="Note"
        @input="onInput"
      />
      <div class="p-objannot__meta">
        <span :class="`is-${noteState}`">{{ STATE_LABEL[noteState] }}</span>
        <span v-if="draft.length > NOTE_LIMIT * 0.8">{{ draft.length.toLocaleString() }} / {{ NOTE_LIMIT.toLocaleString() }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.p-objannot {
  display: flex;
  flex-direction: column;
  gap: 10px;
  transition: opacity var(--dur) var(--ease);
}

.p-objannot.is-loading {
  opacity: 0.55;
}

.p-objannot__row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  min-height: 28px;
}

.p-objannot__star {
  display: inline-flex;
  padding: 5px;
  margin-left: -5px;
  border-radius: var(--r-1);
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease),
    transform var(--dur-fast) var(--ease-out);
}

.p-objannot__star:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}

.p-objannot__star:active {
  transform: scale(0.86);
}

.p-objannot__star.is-on {
  color: #e6b450;
}

.p-objannot__star.is-on :deep(path) {
  fill: currentColor;
}

.p-objannot__tags {
  display: contents;
}

.p-objannot__chip {
  display: inline-flex;
  border-radius: 999px;
  cursor: pointer;
  outline: none;
  transition: transform var(--dur-fast) var(--ease-out);
}

.p-objannot__chip:focus-visible {
  box-shadow: 0 0 0 2px var(--accent-soft);
}

.p-objannot__chip:hover {
  transform: translateY(-1px);
}

.p-objannot__add {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 24px;
  padding: 0 9px;
  border-radius: 999px;
  font-size: 11.5px;
  color: var(--fg-faint);
  box-shadow: inset 0 0 0 1px var(--line);
  transition:
    color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-objannot__add:hover:not(:disabled),
.p-objannot__add[data-state='open'] {
  color: var(--fg);
  background: var(--hover);
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-objannot__note {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.p-objannot__note textarea {
  width: 100%;
  min-height: 60px;
  padding: 10px 12px;
  border: 0;
  border-radius: var(--r-3);
  outline: none;
  resize: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-sans);
  font-size: 13px;
  line-height: 1.6;
  color: var(--fg);
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-objannot__note textarea:focus {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-objannot__note textarea::placeholder {
  color: var(--fg-faint);
}

.p-objannot__meta {
  display: flex;
  justify-content: space-between;
  min-height: 14px;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-objannot__meta .is-error {
  color: var(--err);
}

.p-objannot-tag-enter-from,
.p-objannot-tag-leave-to {
  opacity: 0;
  transform: scale(0.9);
}

.p-objannot-tag-leave-active,
.p-objannot-tag-enter-active {
  transition:
    opacity var(--dur-fast) var(--ease),
    transform var(--dur-fast) var(--ease);
}
</style>

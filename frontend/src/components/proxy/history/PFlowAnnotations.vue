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
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import PTagChip from '@/components/annotations/PTagChip.vue'
import PTagPopover from '@/components/annotations/PTagPopover.vue'
import PFlowNote from './PFlowNote.vue'
import { useNoteDraft } from '@/composables/useNoteDraft'
import { useAnnotationsStore } from '@/stores/annotations'
import { useUiStore } from '@/stores/ui'
import type { ProxyEntry } from '@/types'
import { tagPath } from '@/utils/tagPage'

interface Props {
  request:   ProxyEntry
  note:      string | null | undefined
  loaded:    boolean
  noteFocus: number
}

const props = defineProps<Props>()

const tagsOpen = defineModel<boolean>('tagsOpen', { default: false })

const annotations = useAnnotationsStore()
const router = useRouter()
const ui = useUiStore()

const field = ref<InstanceType<typeof PFlowNote> | null>(null)
const writing = ref<boolean>(false)

const flowId = computed<number | null>(() => (props.loaded ? props.request.id : null))
const stored = computed(() => props.note)

const { draft, state, edit } = useNoteDraft(flowId, stored)

const tags = computed(() => props.request.tag_ids.map((id) => annotations.tagById.get(id)).filter((tag) => tag !== undefined))
const showNote = computed<boolean>(() => writing.value || Boolean(draft.value))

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

/**
 * Open the tag's page, unless the click was on the chip's remove button.
 */
function openTag(event: Event, id: number): void {
  if (!(event.target as HTMLElement).closest('button')) {
    void router.push(tagPath(id))
  }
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
        <span
          v-for="tag in tags"
          :key="tag!.id"
          role="link"
          tabindex="0"
          class="p-annot__chip"
          :title="`${tag!.count.toLocaleString()} tagged · everything with this tag`"
          @click="openTag($event, tag!.id)"
          @keydown.enter="openTag($event, tag!.id)"
        >
          <PTagChip :name="tag!.name" :color="tag!.color" removable @remove="removeTag(tag!.id)" />
        </span>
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

    <PFlowNote v-if="showNote" ref="field" :draft="draft" :state="state" @edit="edit" @leave="writing = false" />
  </section>
</template>

<style scoped>
.p-annot__chip {
  display: inline-flex;
  border-radius: var(--r-2);
  cursor: pointer;
}

.p-annot__chip:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 1px;
}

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
  color: var(--star);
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

.p-annot__tag-enter-from,
.p-annot__tag-leave-to {
  opacity: 0;
  transform: scale(0.9);
}

.p-annot__tag-leave-active {
  transition: opacity var(--dur-fast) var(--ease), transform var(--dur-fast) var(--ease);
}
</style>

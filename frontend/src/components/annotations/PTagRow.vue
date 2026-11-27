<script setup lang="ts">
/**
 * One tag in the tag manager: its colour (a palette swatch row on
 * click), its name (renamed in place, Enter saves, Escape cancels), how
 * many objects carry it, and delete with an in-place confirmation that
 * says what it removes.
 */

import { nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Tag, TagColor } from '@/api/annotationTypes'
import { useAnnotationsStore } from '@/stores/annotations'
import { useUiStore } from '@/stores/ui'
import { TAG_COLORS, tagHex } from '@/utils/tagColors'

interface Props {
  tag: Tag
}

const props = defineProps<Props>()

const annotations = useAnnotationsStore()
const ui = useUiStore()

const renaming = ref<boolean>(false)
const name = ref<string>('')
const picking = ref<boolean>(false)
const confirming = ref<boolean>(false)
const busy = ref<boolean>(false)
const field = ref<HTMLInputElement | null>(null)

async function act(action: () => Promise<unknown>, message: string): Promise<boolean> {
  busy.value = true

  try {
    await action()
    ui.notify(message)

    return true
  } catch (error) {
    ui.fail(error)

    return false
  } finally {
    busy.value = false
  }
}

function startRename(): void {
  name.value = props.tag.name
  renaming.value = true
  void nextTick(() => field.value?.select())
}

async function rename(): Promise<void> {
  const next = name.value.trim()

  if (!next || next === props.tag.name) {
    renaming.value = false

    return
  }

  if (await act(() => annotations.updateTag(props.tag.id, { name: next }), `Renamed to ${next}`)) {
    renaming.value = false
  }
}

async function recolor(color: TagColor): Promise<void> {
  picking.value = false

  if (color !== props.tag.color) {
    await act(() => annotations.updateTag(props.tag.id, { color }), `${props.tag.name} is now ${color}`)
  }
}

function remove(): void {
  void act(() => annotations.deleteTag(props.tag.id), `Tag ${props.tag.name} deleted`)
}
</script>

<template>
  <li class="p-tagrow" :class="{ 'is-confirming': confirming }">
    <div class="p-tagrow__main">
      <button type="button" class="p-tagrow__swatch" :style="{ background: tagHex(tag.color) }" :aria-label="`Colour of ${tag.name}`" @click="picking = !picking" />

      <input
        v-if="renaming"
        ref="field"
        v-model="name"
        class="p-tagrow__input"
        maxlength="48"
        spellcheck="false"
        :aria-label="`Rename ${tag.name}`"
        @keydown.enter.prevent="rename"
        @keydown.esc.stop.prevent="renaming = false"
        @blur="rename"
      />
      <button v-else type="button" class="p-tagrow__name" title="Rename" @click="startRename">{{ tag.name }}</button>

      <span class="p-tagrow__count">{{ tag.count.toLocaleString() }}</span>

      <button v-if="!confirming" type="button" class="p-tagrow__delete" :aria-label="`Delete ${tag.name}`" :disabled="busy" @click="confirming = true">
        <PIcon name="close" :size="12" />
      </button>
    </div>

    <div v-if="picking" class="p-tagrow__palette" role="radiogroup" :aria-label="`Colour of ${tag.name}`">
      <button
        v-for="color in TAG_COLORS"
        :key="color.value"
        type="button"
        role="radio"
        :aria-checked="color.value === tag.color"
        :title="color.label"
        :class="{ 'is-on': color.value === tag.color }"
        :style="{ background: color.hex }"
        @click="recolor(color.value)"
      />
    </div>

    <div v-if="confirming" class="p-tagrow__confirm">
      <span>{{ tag.count ? `Removes it from ${tag.count.toLocaleString()} ${tag.count === 1 ? 'object' : 'objects'} and from saved views.` : 'Not used anywhere.' }}</span>
      <button type="button" :disabled="busy" @click="confirming = false">Keep</button>
      <button type="button" class="is-danger" :disabled="busy" @click="remove">Delete</button>
    </div>
  </li>
</template>

<style scoped>
.p-tagrow {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 6px 8px;
  border-radius: var(--r-2);
  transition: background-color var(--dur-fast) var(--ease);
}

.p-tagrow:hover,
.p-tagrow.is-confirming {
  background: var(--hover);
}

.p-tagrow__main {
  display: flex;
  align-items: center;
  gap: 10px;
}

.p-tagrow__swatch {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  border-radius: 50%;
  box-shadow: 0 0 0 3px var(--surface-2);
}

.p-tagrow__name,
.p-tagrow__input {
  flex: 1;
  min-width: 0;
  height: 26px;
  padding: 0 6px;
  border-radius: var(--r-1);
  font-size: 13px;
  text-align: left;
  color: var(--fg);
}

.p-tagrow__name:hover {
  background: var(--surface-3);
}

.p-tagrow__input {
  border: 0;
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
}

.p-tagrow__count {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-tagrow__delete {
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-1);
  color: var(--fg-faint);
  opacity: 0;
  transition: opacity var(--dur-fast) var(--ease), color var(--dur-fast) var(--ease);
}

.p-tagrow:hover .p-tagrow__delete,
.p-tagrow__delete:focus-visible {
  opacity: 1;
}

.p-tagrow__delete:hover {
  color: var(--err);
}

.p-tagrow__palette {
  display: flex;
  gap: 8px;
  padding-left: 24px;
}

.p-tagrow__palette button {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  transition: transform var(--dur-fast) var(--ease-out);
}

.p-tagrow__palette button:hover {
  transform: scale(1.15);
}

.p-tagrow__palette button.is-on {
  box-shadow:
    0 0 0 2px var(--surface-2),
    0 0 0 3.5px var(--fg);
}

.p-tagrow__confirm {
  display: flex;
  align-items: center;
  gap: 6px;
  padding-left: 24px;
}

.p-tagrow__confirm span {
  flex: 1;
  font-size: 12px;
  line-height: 1.45;
  color: var(--fg-subtle);
}

.p-tagrow__confirm button {
  height: 26px;
  padding: 0 10px;
  border-radius: var(--r-1);
  font-size: 12px;
  font-weight: 600;
  color: var(--fg-muted);
}

.p-tagrow__confirm button.is-danger {
  color: #fff;
  background: var(--err);
}
</style>

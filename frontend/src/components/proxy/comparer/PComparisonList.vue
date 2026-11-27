<script setup lang="ts">
/**
 * Comparisons in the proxy sidebar: the working comparison, then saved
 * ones, pinned first. Picking one opens it in the Comparer. Right-click a
 * saved comparison to open it, rename it in place, pin or unpin it, edit
 * its title and note in the side panel, copy its note reference
 * (`[[comparison:id]]`) or delete it (with an in-place confirmation).
 */

import { nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PComparisonPanel from './PComparisonPanel.vue'
import type { Comparison } from '@/api/comparerTypes'
import { ContextMenu, ContextMenuContent, ContextMenuItem, ContextMenuSeparator, ContextMenuTrigger } from '@/components/ui/context-menu'
import { useComparerStore } from '@/stores/comparer'
import { useComparisonsStore } from '@/stores/comparisons'
import { useUiStore } from '@/stores/ui'
import { sideLabel } from '@/utils/comparerOptions'

const emit = defineEmits<{ pick: [] }>()

const comparer = useComparerStore()
const comparisons = useComparisonsStore()
const ui = useUiStore()

const renaming = ref<number | null>(null)
const confirming = ref<number | null>(null)
const draft = ref<string>('')
const field = ref<HTMLInputElement[]>([])
const editing = ref<Comparison | null>(null)
const panel = ref<boolean>(false)

function pick(id: number | null): void {
  comparer.open(id).then(() => emit('pick')).catch(ui.fail)
}

async function startRename(item: Comparison): Promise<void> {
  renaming.value = item.id
  draft.value = item.title ?? ''
  await nextTick()
  field.value[0]?.select()
}

async function rename(item: Comparison): Promise<void> {
  const title = draft.value.trim()

  renaming.value = null

  if (title && title !== item.title) {
    await comparisons.update(item.id, { title }).catch(ui.fail)
  }
}

function pin(item: Comparison): void {
  comparisons.update(item.id, { pinned: !item.pinned }).catch(ui.fail)
}

function details(item: Comparison): void {
  editing.value = item
  panel.value = true
}

function copyRef(item: Comparison): void {
  navigator.clipboard.writeText(`[[comparison:${item.id}]]`).then(() => ui.notify('Note reference copied')).catch(ui.fail)
}

async function remove(item: Comparison): Promise<void> {
  confirming.value = null

  try {
    await comparisons.remove(item.id)

    if (comparer.current?.id === item.id) {
      await comparer.open(null)
    }

    ui.notify(`Deleted comparison ${item.title}`)
  } catch (error) {
    ui.fail(error)
  }
}
</script>

<template>
  <div class="p-cmp-list">
    <button type="button" class="p-cmp-item" :class="{ 'is-active': !comparer.current?.saved }" @click="pick(null)">
      <PIcon name="layers" :size="13" />
      <span class="p-cmp-item__name is-working">Working comparison</span>
    </button>

    <ContextMenu v-for="item in comparisons.items" :key="item.id" :modal="false">
      <ContextMenuTrigger as-child>
        <div class="p-cmp-row" :class="{ 'is-active': comparer.current?.id === item.id }">
          <form v-if="renaming === item.id" class="p-cmp-row__rename" @submit.prevent="rename(item)">
            <input ref="field" v-model="draft" maxlength="200" aria-label="Comparison title" @blur="rename(item)" @keydown.esc="renaming = null" />
          </form>

          <div v-else-if="confirming === item.id" class="p-cmp-row__confirm">
            <span>Delete {{ item.title }}?</span>
            <button type="button" @click="confirming = null">Keep</button>
            <button type="button" class="is-danger" @click="remove(item)">Delete</button>
          </div>

          <button v-else type="button" class="p-cmp-item" :title="`A: ${sideLabel(item.left)}\nB: ${sideLabel(item.right)}${item.note ? `\n\n${item.note}` : ''}`" @click="pick(item.id)">
            <span class="p-cmp-item__dot" :class="{ 'is-gone': item.left?.missing || item.right?.missing }" />
            <span class="p-cmp-item__name">{{ item.title }}</span>
            <PIcon v-if="item.note" name="note" :size="11" class="p-cmp-item__meta" />
            <PIcon v-if="item.pinned" name="dot" :size="10" class="p-cmp-item__pin" />
          </button>
        </div>
      </ContextMenuTrigger>

      <ContextMenuContent class="w-52">
        <ContextMenuItem @select="pick(item.id)">Open</ContextMenuItem>
        <ContextMenuItem @select="startRename(item)">Rename</ContextMenuItem>
        <ContextMenuItem @select="pin(item)">{{ item.pinned ? 'Unpin' : 'Pin to top' }}</ContextMenuItem>
        <ContextMenuItem @select="details(item)">Edit note…</ContextMenuItem>
        <ContextMenuItem @select="copyRef(item)">Copy note reference</ContextMenuItem>
        <ContextMenuSeparator class="bg-hair" />
        <ContextMenuItem class="p-cmp-row__danger" @select="confirming = item.id">Delete comparison</ContextMenuItem>
      </ContextMenuContent>
    </ContextMenu>

    <PComparisonPanel v-model:open="panel" :edit="editing" />
  </div>
</template>

<style scoped src="./comparison-list.css"></style>

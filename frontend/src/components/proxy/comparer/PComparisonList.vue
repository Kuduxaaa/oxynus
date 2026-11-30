<script setup lang="ts">
/**
 * Comparisons in the proxy sidebar: the working comparison, then saved
 * ones, pinned first. Picking one opens it in the Comparer. Right-click a
 * saved comparison (or Shift+F10 on it) to open it, rename it in place
 * (also F2), pin or unpin it, edit its title and note in the side panel,
 * copy its note reference (`[[comparison:id]]`), attach it to the agent
 * conversation, or delete it after a confirmation in the row (also
 * Delete). The items come from `comparisonMenu`.
 */

import { nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import PRowConfirm from '@/components/molecules/PRowConfirm.vue'
import PComparisonPanel from './PComparisonPanel.vue'
import type { Comparison } from '@/api/comparerTypes'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { useComparerStore } from '@/stores/comparer'
import { useComparisonsStore } from '@/stores/comparisons'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import { sideLabel } from '@/utils/comparerOptions'
import { onMenuKey } from '@/utils/menuKey'
import { comparisonMenu, type ComparisonAction } from '@/utils/menus/proxy'

const emit = defineEmits<{ pick: [] }>()

const comparer = useComparerStore()
const comparisons = useComparisonsStore()
const ui = useUiStore()
const targets = useTargetsStore()
const menu = useObjectMenu()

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

/**
 * Open a new finding shown by this comparison: the right-hand request's
 * target, URL and title, with `[[comparison:id]]` and both requests
 * referenced in the description, so the finding links to what shows it.
 */
function createFinding(item: Comparison): void {
  const right = item.right ?? item.left

  if (!right || !item.left || !item.right) {
    return
  }

  const host = right.host.toLowerCase()
  const target = targets.items.find((entry) => entry.identifier.replace(/^\w+:\/\//, '').split(/[/:]/)[0]?.toLowerCase() === host)

  ui.open('finding', {
    targetId: target?.id,
    prefill:  {
      title:       (item.title ?? `${right.method} ${right.path}`).slice(0, 200),
      affectedUrl: `${right.scheme}://${right.host}${[80, 443].includes(right.port) ? '' : `:${right.port}`}${right.path}`,
      description: `Shown by [[comparison:${item.id}]]: [[flow:${item.left.id}]] against [[flow:${item.right.id}]].`,
    },
  })
}

function run(item: Comparison, action: ComparisonAction): void {
  switch (action) {
    case 'open':   pick(item.id); break
    case 'rename': void startRename(item); break
    case 'pin':    pin(item); break
    case 'note':   details(item); break
    case 'finding': createFinding(item); break
    case 'link':   void menu.copyLink('comparison', item.id); break
    case 'attach': menu.attach('comparison', item.id, item.title ?? `Comparison #${item.id}`); break
    case 'delete': confirming.value = item.id; break
  }
}

function onKey(event: KeyboardEvent, item: Comparison): void {
  if (event.key === 'F2') {
    event.preventDefault()
    void startRename(item)
  } else if (event.key === 'Delete') {
    event.preventDefault()
    confirming.value = item.id
  } else {
    onMenuKey(event)
  }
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

          <PRowConfirm v-else-if="confirming === item.id" :message="`Delete ${item.title}?`" :height="30" @keep="confirming = null" @confirm="remove(item)" />

          <button v-else type="button" class="p-cmp-item" :title="`A: ${sideLabel(item.left)}\nB: ${sideLabel(item.right)}${item.note ? `\n\n${item.note}` : ''}`" @click="pick(item.id)" @keydown="onKey($event, item)">
            <span class="p-cmp-item__dot" :class="{ 'is-gone': item.left?.missing || item.right?.missing }" />
            <span class="p-cmp-item__name">{{ item.title }}</span>
            <PIcon v-if="item.note" name="note" :size="11" class="p-cmp-item__meta" />
            <PIcon v-if="item.pinned" name="dot" :size="10" class="p-cmp-item__pin" />
          </button>
        </div>
      </ContextMenuTrigger>

      <PObjectMenu :items="comparisonMenu(item.pinned, Boolean(item.left && item.right && !item.left.missing && !item.right.missing))" :label="item.title ?? ''" @pick="(action: ComparisonAction) => run(item, action)" />
    </ContextMenu>

    <PComparisonPanel v-model:open="panel" :edit="editing" />
  </div>
</template>

<style scoped src="./comparison-list.css"></style>

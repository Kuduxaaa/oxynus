<script setup lang="ts">
/**
 * Saved views of the program directory, in the filter bar: a menu that
 * lists them (pinned first) to apply one, saves the current filters,
 * sort and search under a name, and pins, renames or deletes a view.
 * The view applied last is marked.
 */

import { nextTick, onMounted, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { bountyApi } from '@/api/resources'
import type { DirectoryQuery, SavedProgramView } from '@/api/bountyTypes'
import { useUiStore } from '@/stores/ui'

const props = defineProps<{ current: DirectoryQuery }>()

const emit = defineEmits<{ apply: [query: DirectoryQuery] }>()

const ui = useUiStore()

const views = ref<SavedProgramView[]>([])
const applied = ref<number | null>(null)
const naming = ref<boolean>(false)
const draft = ref<string>('')
const field = ref<HTMLInputElement | null>(null)

async function load(): Promise<void> {
  views.value = await bountyApi.views().catch(() => [])
}

function apply(view: SavedProgramView): void {
  applied.value = view.id
  emit('apply', view.query)
}

async function startNaming(): Promise<void> {
  naming.value = true
  draft.value = ''
  await nextTick()
  field.value?.focus()
}

async function save(): Promise<void> {
  const name = draft.value.trim()

  naming.value = false

  if (!name) return

  try {
    const { limit: _limit, offset: _offset, ...query } = props.current
    const view = await bountyApi.createView({ name, query })

    applied.value = view.id
    ui.notify(`Saved view ${name}`)
    await load()
  } catch (error) {
    ui.fail(error)
  }
}

async function togglePin(view: SavedProgramView): Promise<void> {
  try {
    await bountyApi.updateView(view.id, { pinned: !view.pinned })
    await load()
  } catch (error) {
    ui.fail(error)
  }
}

async function remove(view: SavedProgramView): Promise<void> {
  try {
    await bountyApi.deleteView(view.id)

    if (applied.value === view.id) applied.value = null

    ui.notify(`Deleted view ${view.name}`)
    await load()
  } catch (error) {
    ui.fail(error)
  }
}

onMounted(load)
</script>

<template>
  <form v-if="naming" class="p-saved-views__name" @submit.prevent="save">
    <input ref="field" v-model="draft" maxlength="64" placeholder="Name this view" aria-label="Name of the saved view" @keydown.esc.prevent="naming = false" @blur="save" />
  </form>

  <DropdownMenu v-else @update:open="(open: boolean) => open && load()">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-saved-views__trigger" :class="{ 'is-set': applied !== null }">
        <PIcon name="layers" :size="12" />
        <span>{{ views.find((view) => view.id === applied)?.name ?? 'Views' }}</span>
        <PIcon name="chevron-down" :size="11" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" class="w-64">
      <DropdownMenuLabel>Saved views</DropdownMenuLabel>

      <p v-if="!views.length" class="p-saved-views__empty">None yet. Set filters, then save them here.</p>

      <div v-for="view in views" :key="view.id" class="p-saved-views__row">
        <DropdownMenuItem class="p-saved-views__item" @select="apply(view)">
          <PIcon v-if="view.pinned" name="star" :size="12" class="p-saved-views__pin" />
          <span class="truncate">{{ view.name }}</span>
          <PIcon v-if="view.id === applied" name="check" :size="12" class="ml-auto" />
        </DropdownMenuItem>
        <button type="button" class="p-saved-views__icon" :aria-label="view.pinned ? `Unpin ${view.name}` : `Pin ${view.name}`" @click="togglePin(view)">
          <PIcon name="star" :size="12" />
        </button>
        <button type="button" class="p-saved-views__icon" :aria-label="`Delete ${view.name}`" @click="remove(view)">
          <PIcon name="trash" :size="12" />
        </button>
      </div>

      <DropdownMenuSeparator class="bg-hair" />

      <DropdownMenuItem class="gap-2" @select="startNaming">
        <PIcon name="plus" :size="12" />
        Save current filters…
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-saved-views__trigger {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  max-width: 200px;
  padding: 0 10px;
  border: 1px solid var(--line);
  border-radius: 999px;
  font-size: 12px;
  color: var(--fg-muted);
  transition: background-color var(--dur-fast) var(--ease), color var(--dur-fast) var(--ease);
}

.p-saved-views__trigger span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-saved-views__trigger:hover,
.p-saved-views__trigger[data-state='open'] {
  background: var(--hover);
  color: var(--fg);
}

.p-saved-views__trigger.is-set {
  color: var(--fg);
  border-color: color-mix(in srgb, var(--accent) 35%, transparent);
}

.p-saved-views__name input {
  width: 180px;
  height: 30px;
  padding: 0 10px;
  border: 0;
  border-radius: 999px;
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  font-size: 12px;
  color: var(--fg);
}

.p-saved-views__empty {
  margin: 2px 8px 6px;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-saved-views__row {
  display: flex;
  align-items: center;
}

.p-saved-views__item {
  flex: 1;
  min-width: 0;
  gap: 8px;
}

.p-saved-views__pin {
  color: var(--star, var(--accent));
}

.p-saved-views__icon {
  width: 26px;
  height: 26px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-1);
  color: var(--fg-faint);
}

.p-saved-views__icon:hover {
  background: var(--hover);
  color: var(--fg);
}
</style>

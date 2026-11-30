<script setup lang="ts" generic="K extends string">
/**
 * A sortable column header of a data table: a button that sorts by the
 * column, an arrow for the current order, and `aria-sort` on the cell.
 * A click sorts, a second click reverses (`utils/tableSort.ts`); the
 * table decides what sorting means. `as="div"` renders it for grids built
 * of divs, as a `columnheader`.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import { ariaSort, type SortState } from '@/utils/tableSort'

interface Props {
  column: K
  label:  string
  state:  SortState<K>
  title?: string
  numeric?: boolean
  as?: 'th' | 'div'
}

withDefaults(defineProps<Props>(), { title: undefined, numeric: false, as: 'th' })

const emit = defineEmits<{ sort: [column: K] }>()
</script>

<template>
  <component :is="as" :role="as === 'div' ? 'columnheader' : undefined" :aria-sort="ariaSort(state, column)" class="p-sort-cell" :class="{ 'is-num': numeric }">
    <button type="button" class="p-sort-head" :class="{ 'is-sorted': state.key === column }" :title="title" @click="emit('sort', column)">
      <span>{{ label }}</span>
      <PIcon
        :name="state.key === column ? (state.order === 'asc' ? 'chevron-up' : 'chevron-down') : 'chevrons-up-down'"
        :size="11"
        class="p-sort-head__icon"
        aria-hidden="true"
      />
    </button>
  </component>
</template>

<style scoped>
.p-sort-head {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 100%;
  padding: 0;
  border-radius: var(--r-1);
  font: inherit;
  letter-spacing: inherit;
  text-transform: inherit;
  color: inherit;
}

.p-sort-cell.is-num {
  text-align: end;
}

.p-sort-cell.is-num .p-sort-head {
  flex-direction: row-reverse;
}

.p-sort-head__icon {
  flex-shrink: 0;
  opacity: 0;
  transition: opacity var(--dur-fast) var(--ease);
}

.p-sort-head:hover .p-sort-head__icon,
.p-sort-head:focus-visible .p-sort-head__icon {
  opacity: 0.6;
}

.p-sort-head.is-sorted {
  color: var(--fg);
}

.p-sort-head.is-sorted .p-sort-head__icon {
  opacity: 1;
}

.p-sort-head:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
}
</style>

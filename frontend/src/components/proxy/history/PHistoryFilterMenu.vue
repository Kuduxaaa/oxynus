<script setup lang="ts" generic="T extends string">
/**
 * One filter dropdown of the HTTP history toolbar: a button showing the
 * filter's name and current choice, opening a list of checkable options.
 * The `item` slot renders an option; it defaults to the option's label.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

interface Option {
  id:    T
  label: string
}

interface Props {
  label:     string
  summary:   string
  options:   Option[]
  selected:  Set<T>
  menuClass: string
}

defineProps<Props>()

const emit = defineEmits<{ toggle: [id: T] }>()

defineSlots<{ item?: (props: { option: Option }) => unknown; footer?: () => unknown }>()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-history__filter" :class="{ 'is-set': selected.size }">
        {{ label }} <b>{{ summary }}</b>
        <PIcon name="chevron-down" :size="12" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="start" :class="menuClass">
      <DropdownMenuCheckboxItem
        v-for="option in options"
        :key="option.id"
        :model-value="selected.has(option.id)"
        @select.prevent="emit('toggle', option.id)"
      >
        <slot name="item" :option="option">{{ option.label }}</slot>
      </DropdownMenuCheckboxItem>

      <slot name="footer" />
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-history__filter {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 10px 0 12px;
  border-radius: var(--r-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
  color: var(--fg-subtle);
  white-space: nowrap;
  transition:
    box-shadow var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-history__filter:hover,
.p-history__filter[data-state='open'] {
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg-muted);
}

.p-history__filter b {
  max-width: 160px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-weight: 500;
  color: var(--fg);
}

.p-history__filter.is-set {
  box-shadow: inset 0 0 0 1px var(--accent-strong);
}

.p-history__filter svg {
  color: var(--fg-faint);
}
</style>

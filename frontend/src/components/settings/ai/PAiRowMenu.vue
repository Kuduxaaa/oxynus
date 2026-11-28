<script setup lang="ts">
/**
 * The menu content of one connection, the same items for its ⋯ menu
 * (`variant="dropdown"`) and its right-click menu (`variant="context"`),
 * with the connection named on top. Picking an item emits its action;
 * the row runs it.
 */

import { computed } from 'vue'
import { ContextMenuContent, ContextMenuItem, ContextMenuLabel, ContextMenuSeparator } from '@/components/ui/context-menu'
import { DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'
import type { RowAction, RowMenuItem } from '@/utils/connections/rowMenu'

interface Props {
  name:    string
  items:   RowMenuItem[]
  variant: 'dropdown' | 'context'
}

const props = defineProps<Props>()

const emit = defineEmits<{ pick: [action: RowAction] }>()

const parts = computed(() => props.variant === 'context'
  ? { content: ContextMenuContent, item: ContextMenuItem, label: ContextMenuLabel, separator: ContextMenuSeparator }
  : { content: DropdownMenuContent, item: DropdownMenuItem, label: DropdownMenuLabel, separator: DropdownMenuSeparator })
</script>

<template>
  <component :is="parts.content" :align="variant === 'dropdown' ? 'end' : undefined" class="w-56">
    <component :is="parts.label" class="p-ai-menu__label">{{ name }}</component>

    <template v-for="item in items" :key="item.action">
      <component :is="parts.separator" v-if="item.separated" class="bg-hair" />
      <component :is="parts.item" :class="{ 'p-conn-danger': item.danger }" @select="emit('pick', item.action)">{{ item.label }}</component>
    </template>
  </component>
</template>

<script setup lang="ts">
/**
 * The ⋯ menu of a narrow message viewer toolbar: the secondary tools
 * (line numbers, fold all, unfold all, download) that sit in the toolbar
 * itself when the viewer is wide enough. Rendered only when one of them
 * applies.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import PMessageDownloadItems from './PMessageDownloadItems.vue'

interface Props {
  foldable:    boolean
  numbered:    boolean
  downloadUrl: string | null
}

defineProps<Props>()

const emit = defineEmits<{ foldAll: []; unfoldAll: [] }>()

const numbers = defineModel<boolean>('numbers', { required: true })
</script>

<template>
  <DropdownMenu v-if="foldable || numbered || downloadUrl">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-message__tool" aria-label="More viewer options" title="More">
        <PIcon name="more" :size="13" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" :side-offset="6" class="w-52">
      <DropdownMenuCheckboxItem v-if="numbered" :model-value="numbers" @select.prevent="numbers = !numbers">
        Line numbers
      </DropdownMenuCheckboxItem>

      <DropdownMenuSeparator v-if="numbered && foldable" class="bg-hair" />

      <template v-if="foldable">
        <DropdownMenuItem @select="emit('foldAll')">
          <PIcon name="chevron-right" :size="14" />
          Fold all blocks
        </DropdownMenuItem>
        <DropdownMenuItem @select="emit('unfoldAll')">
          <PIcon name="chevron-down" :size="14" />
          Unfold every block
        </DropdownMenuItem>
      </template>

      <template v-if="downloadUrl">
        <DropdownMenuSeparator v-if="numbered || foldable" class="bg-hair" />

        <DropdownMenuSub>
          <DropdownMenuSubTrigger>
            <PIcon name="external" :size="14" />
            Download body
          </DropdownMenuSubTrigger>
          <DropdownMenuSubContent class="w-60">
            <PMessageDownloadItems :url="downloadUrl" />
          </DropdownMenuSubContent>
        </DropdownMenuSub>
      </template>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

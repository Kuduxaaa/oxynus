<script setup lang="ts">
/**
 * Download menu of the message viewer: an icon button that opens the
 * download choices (`PMessageDownloadItems`).
 */

import PIcon from '@/components/atoms/PIcon.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import PMessageDownloadItems from './PMessageDownloadItems.vue'

interface Props {
  url: string
}

defineProps<Props>()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-message__tool" aria-label="Download the body" title="Download the body">
        <PIcon name="external" :size="13" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" :side-offset="6" class="w-60">
      <PMessageDownloadItems :url="url" />
    </DropdownMenuContent>
  </DropdownMenu>
</template>

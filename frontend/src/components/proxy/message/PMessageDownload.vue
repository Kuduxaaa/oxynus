<script setup lang="ts">
/**
 * Download menu of the message viewer.
 *
 * Every download states what it contains: a copy with secrets masked, or
 * the bytes as captured. The export policy (Settings > Privacy) decides
 * what is offered; the backend enforces it either way.
 */

import { computed } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useRedactionStore } from '@/stores/redaction'
import { downloadHref } from '@/utils/download'

interface Props {
  url: string
}

const props = defineProps<Props>()

const redaction = useRedactionStore()
const router = useRouter()

const mode = computed(() => redaction.policy?.export.mode ?? 'redact')

function save(reveal: boolean): void {
  const link = document.createElement('a')

  link.href = downloadHref(props.url, reveal)
  link.download = ''
  link.rel = 'noopener'
  link.click()
}
</script>

<template>
  <DropdownMenu @update:open="(open) => open && redaction.ensure()">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-message__tool" aria-label="Download the body" title="Download the body">
        <PIcon name="external" :size="13" />
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" :side-offset="6" class="w-60">
      <DropdownMenuLabel class="p-download__label">Download body</DropdownMenuLabel>

      <DropdownMenuItem @select="save(false)">
        <PIcon name="lock" :size="14" />
        Secrets masked
      </DropdownMenuItem>

      <DropdownMenuItem v-if="mode !== 'redact'" @select="save(true)">
        <PIcon name="eye" :size="14" />
        As captured
      </DropdownMenuItem>

      <template v-else>
        <DropdownMenuSeparator class="bg-hair" />
        <DropdownMenuItem class="p-download__hint" @select="router.push('/settings')">
          Exports always mask secrets. Change in Settings
        </DropdownMenuItem>
      </template>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-download__label {
  font-size: 11px;
  font-weight: 600;
  color: var(--fg-faint);
}

.p-download__hint {
  font-size: 12px;
  line-height: 1.45;
  white-space: normal;
  color: var(--fg-faint);
}
</style>

<script setup lang="ts">
/**
 * HAR menu of the history toolbar: export the selection (or, without one,
 * every request matching the filters) with secrets masked, or as
 * captured when the export policy allows it; and import a HAR file in the
 * docked panel.
 */

import { computed, ref } from 'vue'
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
import PHarImport from './PHarImport.vue'
import { useHarExport } from '@/composables/useHarExport'
import { harScopeLabel, type HarExportScope } from '@/utils/har'

interface Props {
  scope:    HarExportScope
  filtered: boolean
}

const props = defineProps<Props>()

const router = useRouter()
const importing = ref<boolean>(false)

const exporter = useHarExport(() => props.scope)

const label = computed<string>(() => harScopeLabel(props.scope, props.filtered))
</script>

<template>
  <DropdownMenu @update:open="(value: boolean) => value && exporter.loadPolicy()">
    <DropdownMenuTrigger as-child>
      <button type="button" class="p-harmenu" :disabled="exporter.exporting.value" title="Import or export HAR">
        <PIcon name="download" :size="13" />
        HAR
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" :side-offset="6" class="w-64">
      <DropdownMenuLabel class="p-harmenu__label">Export · {{ label }}</DropdownMenuLabel>

      <DropdownMenuItem @select="exporter.review(false, label)">
        <PIcon name="lock" :size="14" />
        Secrets masked
      </DropdownMenuItem>

      <DropdownMenuItem v-if="exporter.canReveal.value" @select="exporter.review(true, label)">
        <PIcon name="eye" :size="14" />
        As captured
      </DropdownMenuItem>

      <DropdownMenuItem v-else class="p-harmenu__hint" @select="router.push('/settings')">
        Exports always mask secrets. Change in Settings
      </DropdownMenuItem>

      <DropdownMenuSeparator class="bg-hair" />

      <DropdownMenuItem @select="importing = true">
        <PIcon name="upload" :size="14" />
        Import HAR…
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>

  <PHarImport v-if="importing" v-model:open="importing" />
</template>

<style scoped>
.p-harmenu {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 10px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-harmenu:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}

.p-harmenu__label {
  font-size: 11px;
  font-weight: 600;
  color: var(--fg-faint);
}

.p-harmenu__hint {
  font-size: 12px;
  line-height: 1.45;
  white-space: normal;
  color: var(--fg-faint);
}
</style>

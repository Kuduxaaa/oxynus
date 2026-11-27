<script setup lang="ts">
/**
 * Collection actions: import, export (format and separator), and a menu
 * with duplicate (here, into this vault, into the global library),
 * archive or restore, and delete with an in-place confirmation.
 */

import { ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { PayloadCollection, PayloadFormat, PayloadSeparator } from '@/api/payloadTypes'
import { usePayloadActions } from '@/composables/usePayloadActions'
import { usePayloadsStore } from '@/stores/payloads'
import { exportUrl } from '@/utils/payloads'

interface Props {
  collection: PayloadCollection
}

const props = defineProps<Props>()

const emit = defineEmits<{ import: [] }>()

const store = usePayloadsStore()
const actions = usePayloadActions()

const confirming = ref<boolean>(false)

const EXPORTS: { label: string; format: PayloadFormat; separator?: PayloadSeparator }[] = [
  { label: 'Text, one per line',  format: 'txt', separator: 'newline' },
  { label: 'Text, comma separated', format: 'txt', separator: 'comma' },
  { label: 'Text, tab separated', format: 'txt', separator: 'tab' },
  { label: 'JSON (re-importable)', format: 'json' },
  { label: 'CSV with sources',    format: 'csv', separator: 'comma' },
]

function download(format: PayloadFormat, separator: PayloadSeparator = 'newline'): void {
  const link = document.createElement('a')

  link.href = exportUrl(store.requireVault(), props.collection.id, format, separator)
  link.download = ''
  link.click()
}
</script>

<template>
  <div class="p-payacts">
    <template v-if="confirming">
      <span class="p-payacts__warn">Delete {{ collection.item_count.toLocaleString() }} items for good?</span>
      <button type="button" class="p-payacts__button" @click="confirming = false">Cancel</button>
      <button type="button" class="p-payacts__button is-danger" @click="actions.remove(collection); confirming = false">Delete</button>
    </template>

    <template v-else>
      <button type="button" class="p-payacts__button is-primary" :disabled="collection.archived" @click="emit('import')">
        <PIcon name="upload" :size="14" />
        Import
      </button>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-payacts__button" :disabled="!collection.item_count">
            <PIcon name="download" :size="14" />
            Export
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="end" :side-offset="6" class="w-56">
          <DropdownMenuLabel class="p-payacts__label">Export {{ collection.item_count.toLocaleString() }} items</DropdownMenuLabel>
          <DropdownMenuItem v-for="item in EXPORTS" :key="item.label" @select="download(item.format, item.separator)">
            {{ item.label }}
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button type="button" class="p-payacts__icon" aria-label="More actions">
            <PIcon name="more" :size="16" />
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent align="end" :side-offset="6" class="w-56">
          <DropdownMenuSub>
            <DropdownMenuSubTrigger>
              <PIcon name="copy" :size="14" />
              Duplicate
            </DropdownMenuSubTrigger>
            <DropdownMenuSubContent class="w-52">
              <DropdownMenuItem @select="actions.duplicate(collection, 'same')">Next to this one</DropdownMenuItem>
              <DropdownMenuItem v-if="collection.scope === 'global'" @select="actions.duplicate(collection, 'vault')">Into this vault</DropdownMenuItem>
              <DropdownMenuItem v-else @select="actions.duplicate(collection, 'global')">Into the global library</DropdownMenuItem>
            </DropdownMenuSubContent>
          </DropdownMenuSub>

          <DropdownMenuItem @select="actions.archive(collection, !collection.archived)">
            <PIcon name="archive" :size="14" />
            {{ collection.archived ? 'Restore' : 'Archive' }}
          </DropdownMenuItem>

          <DropdownMenuSeparator class="bg-hair" />

          <DropdownMenuItem class="p-payacts__danger" @select="confirming = true">
            <PIcon name="trash" :size="14" />
            Delete collection
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </template>
  </div>
</template>

<style scoped>
.p-payacts {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
  min-height: 34px;
}

.p-payacts__button {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 32px;
  padding: 0 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--fg-muted);
  box-shadow: inset 0 0 0 1px var(--line);
  transition: color var(--dur-fast) var(--ease), background-color var(--dur-fast) var(--ease);
}

.p-payacts__button:hover:not(:disabled) {
  color: var(--fg);
  background: var(--hover);
}

.p-payacts__button:disabled {
  opacity: 0.4;
}

.p-payacts__button.is-primary {
  color: var(--bg);
  background: var(--fg);
  box-shadow: none;
}

.p-payacts__button.is-primary:hover:not(:disabled) {
  color: var(--bg);
  background: color-mix(in srgb, var(--fg) 88%, transparent);
}

.p-payacts__button.is-danger {
  color: #fff;
  background: var(--danger-solid);
  box-shadow: none;
}

.p-payacts__icon {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-2);
  color: var(--fg-faint);
  transition: color var(--dur-fast) var(--ease), background-color var(--dur-fast) var(--ease);
}

.p-payacts__icon:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-payacts__warn {
  font-size: 12.5px;
  color: var(--err);
  animation: p-payacts-in var(--dur) var(--ease-out);
}

.p-payacts__label {
  font-size: 11px;
  color: var(--fg-faint);
}

.p-payacts__danger {
  color: var(--err);
}

@keyframes p-payacts-in {
  from {
    opacity: 0;
    transform: translateX(6px);
  }
}
</style>

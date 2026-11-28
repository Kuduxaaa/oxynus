<script setup lang="ts">
/**
 * One connection in the Access list: its name, type and preset, with
 * the full access summary as a second line that wraps instead of being
 * cut. Choosing it shows its permissions; a right click (or Shift+F10 /
 * the menu key) offers the same actions as its row in Connections, and
 * deleting or revoking asks again here.
 */

import { ref, toRef } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { useConnectionRow } from '@/composables/useConnectionRow'
import { t } from '@/i18n'
import { type ConnectionRow, KIND_LABELS } from '@/utils/connections/unified'
import PAiRowMenu from './PAiRowMenu.vue'
import { openContextMenu } from './rowKeys'
import './ai.css'

interface Props {
  row:      ConnectionRow
  selected: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ select: [] }>()

const { items, busy, confirming, question, verb, run, finish } = useConnectionRow(toRef(props, 'row'))

const element = ref<HTMLButtonElement | null>(null)

defineExpose({ focus: () => element.value?.focus() })
</script>

<template>
  <div class="p-ai-access__entry" role="presentation">
    <ContextMenu :modal="false" :disabled="confirming">
      <ContextMenuTrigger as-child>
        <button
          :id="`p-ai-access-${row.key}`"
          ref="element"
          type="button"
          role="option"
          class="p-ai-access__item"
          :class="{ 'is-on': selected }"
          :aria-selected="selected"
          :tabindex="selected ? 0 : -1"
          :title="row.access"
          @click="emit('select')"
          @keydown="openContextMenu($event, element)"
        >
          <span class="p-ai-access__name">
            <strong>{{ row.name }}</strong>
            <span class="p-ai-kind-badge" :data-kind="row.kind">{{ KIND_LABELS[row.kind] }}</span>
          </span>
          <span class="p-ai-access__summary">{{ row.access }}</span>
        </button>
      </ContextMenuTrigger>

      <PAiRowMenu :name="row.name" :items="items" variant="context" @pick="run" />
    </ContextMenu>

    <div v-if="confirming" class="p-ai-access__confirm" role="alert">
      <span>{{ question }}</span>
      <div class="p-conn-actions">
        <PButton variant="ghost" size="sm" @click="confirming = false">{{ t('common.actions.keep') }}</PButton>
        <PButton variant="secondary" size="sm" class="p-conn-danger" :disabled="busy" @click="finish">{{ verb }}</PButton>
      </div>
    </div>
  </div>
</template>

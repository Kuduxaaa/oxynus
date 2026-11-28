<script setup lang="ts">
/**
 * A research reference in a conversation: kind and label, opening the
 * object in its own module. In the composer it can be removed.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useOpenRef } from '@/composables/useOpenRef'
import { kindName, refLabel, type AttachedRef } from '@/utils/agent/refs'
import { maskText } from '@/utils/secrets'

interface Props {
  item:       AttachedRef
  removable?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  removable: false,
})

const emit = defineEmits<{ remove: [] }>()

const open = useOpenRef()

const label = computed<string>(() => maskText(props.item.label?.trim() ? props.item.label : `#${props.item.id}`))
</script>

<template>
  <span class="p-chip">
    <button type="button" class="p-chip__open" :title="`Open ${refLabel(item)}`" @click="open(item)">
      <span class="p-chip__kind">{{ kindName(item.kind) }}</span>
      <span class="p-chip__label">{{ label }}</span>
    </button>
    <button v-if="removable" type="button" class="p-chip__remove" :aria-label="`Remove ${refLabel(item)}`" @click="emit('remove')">
      <PIcon name="close" :size="11" />
    </button>
  </span>
</template>

<style scoped>
.p-chip {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  height: 24px;
  border-radius: 6px;
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12px;
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-chip:hover {
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-chip__open {
  display: inline-flex;
  align-items: baseline;
  gap: 6px;
  min-width: 0;
  padding: 0 8px;
  color: var(--fg);
}

.p-chip__kind {
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--fg-subtle);
}

.p-chip__label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 220px;
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.p-chip__remove {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  margin-right: 2px;
  border-radius: 4px;
  color: var(--fg-faint);
}

.p-chip__remove:hover {
  color: var(--fg);
  background: var(--hover);
}
</style>

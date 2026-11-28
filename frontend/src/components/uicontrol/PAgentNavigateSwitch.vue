<script setup lang="ts">
/**
 * "Let agents navigate" for one conversation (`docs/agents/ui-control.md`):
 * while on, the conversation's agent may open, highlight, select and
 * navigate in this window; while off, its actions are declined and the
 * agent is told so. On by default; an interface preference.
 */

import { computed } from 'vue'
import PToggle from '@/components/atoms/PToggle.vue'
import { useUiControlStore } from '@/stores/uiControl'

interface Props {
  conversationId: number
}

const props = defineProps<Props>()

const control = useUiControlStore()

const allowed = computed<boolean>({
  get: () => control.allows(props.conversationId),
  set: (value) => control.setAllowed(props.conversationId, value),
})
</script>

<template>
  <label class="p-navigate" :title="allowed ? 'The agent can open and highlight things in this window' : 'The agent cannot move this window'">
    <span class="p-navigate__label">Let agents navigate</span>
    <PToggle v-model="allowed" aria-label="Let agents navigate" />
  </label>
</template>

<style scoped>
.p-navigate {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
  font-size: 12px;
  color: var(--fg-subtle);
  cursor: pointer;
}

.p-navigate__label {
  white-space: nowrap;
}
</style>

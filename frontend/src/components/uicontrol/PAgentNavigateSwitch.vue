<script setup lang="ts">
/**
 * "Let agents navigate" for one conversation (`docs/agents/ui-control.md`):
 * while on, the conversation's agent may open, highlight, select and
 * navigate in this window; while off, its actions are declined and the
 * agent is told so. On by default; an interface preference. The Agent
 * page shows it as a labelled switch, the agent panel as a `chip` beside
 * Sharing.
 */

import { computed } from 'vue'
import PToggle from '@/components/atoms/PToggle.vue'
import PAgentAccessChip from '@/components/agent/PAgentAccessChip.vue'
import { useUiControlStore } from '@/stores/uiControl'

interface Props {
  conversationId: number
  chip?:          boolean
}

const props = withDefaults(defineProps<Props>(), {
  chip: false,
})

const control = useUiControlStore()

const allowed = computed<boolean>({
  get: () => control.allows(props.conversationId),
  set: (value) => control.setAllowed(props.conversationId, value),
})

const hint = computed<string>(() => (allowed.value
  ? 'The agent can open and highlight things in this window. Click to stop it.'
  : 'The agent cannot move this window. Click to let it navigate.'))
</script>

<template>
  <PAgentAccessChip v-if="chip" :on="allowed" label="Navigate" icon="crosshair" :hint="hint" @toggle="(value) => (allowed = value)" />

  <label v-else class="p-navigate" :title="hint">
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

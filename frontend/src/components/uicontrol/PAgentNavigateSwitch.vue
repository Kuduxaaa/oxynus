<script setup lang="ts">
/**
 * "Navigate" for one conversation (`docs/agents/ui-control.md`): while
 * on, the conversation's agent may open, highlight, select and navigate
 * in this window; while off, its actions are declined and the agent is
 * told so. On by default; an interface preference. Drawn as a labelled
 * access chip beside Sharing, the same in the Agent page's header and
 * the agent panel.
 */

import { computed } from 'vue'
import PAgentAccessChip from '@/components/agent/PAgentAccessChip.vue'
import { useUiControlStore } from '@/stores/uiControl'

interface Props {
  conversationId: number
}

const props = defineProps<Props>()

const control = useUiControlStore()

const allowed = computed<boolean>(() => control.allows(props.conversationId))

const hint = computed<string>(() => (allowed.value
  ? 'The agent can open and highlight things in this window. Click to stop it.'
  : 'The agent cannot move this window. Click to let it navigate.'))
</script>

<template>
  <PAgentAccessChip :on="allowed" label="Navigate" icon="crosshair" :hint="hint" @toggle="(value) => control.setAllowed(conversationId, value)" />
</template>

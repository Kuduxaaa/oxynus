<script setup lang="ts">
/**
 * An approval request: the operation in the agent's words, what it
 * touches, the grant it relies on and why, with Approve and Deny while
 * it waits (only the user decides). Decided and expired requests stay
 * as a record of what happened.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import type { Approval } from '@/api/bridgeTypes'
import { approvalCard } from '@/utils/agent/approvals'
import { maskText } from '@/utils/secrets'
import PAgentRefChip from './PAgentRefChip.vue'
import './agent-work.css'
import './agent-thread.css'

interface Props {
  approval: Approval | undefined
  fallback: string
}

const props = defineProps<Props>()

const emit = defineEmits<{ decide: [decision: 'approve' | 'deny'] }>()

const busy = ref<boolean>(false)

const card = computed(() => (props.approval ? approvalCard(props.approval) : null))

function decide(decision: 'approve' | 'deny'): void {
  busy.value = true
  emit('decide', decision)
  window.setTimeout(() => (busy.value = false), 1200)
}
</script>

<template>
  <section v-if="card" class="p-turn p-approval" :class="{ 'is-pending': card.actionable }" role="group" :aria-label="`Approval request: ${card.operation}`">
    <div class="p-approval__eyebrow">
      <span>{{ card.actionable ? 'Approval needed' : card.stateLabel }}</span>
      <span v-if="card.expires" class="p-approval__expires">{{ card.expires }}</span>
    </div>

    <p class="p-approval__operation">{{ maskText(card.operation) }}</p>

    <dl class="p-approval__facts">
      <template v-if="card.resources.length">
        <dt>Touches</dt>
        <dd><PAgentRefChip v-for="item in card.resources" :key="`${item.kind}:${item.id}`" :item="item" /></dd>
      </template>
      <template v-if="card.grant">
        <dt>Relies on</dt>
        <dd>{{ card.grant }}</dd>
      </template>
      <template v-if="card.reason">
        <dt>Why</dt>
        <dd>{{ maskText(card.reason) }}</dd>
      </template>
      <template v-if="card.note">
        <dt>Note</dt>
        <dd>{{ maskText(card.note) }}</dd>
      </template>
    </dl>

    <div v-if="card.actionable" class="p-approval__actions">
      <PButton variant="accent" :disabled="busy" @click="decide('approve')">Approve</PButton>
      <PButton variant="ghost" :disabled="busy" @click="decide('deny')">Deny</PButton>
    </div>
  </section>

  <section v-else class="p-turn p-approval" role="group" aria-label="Approval request">
    <div class="p-approval__eyebrow">Approval request</div>
    <p class="p-approval__operation">{{ maskText(fallback) }}</p>
  </section>
</template>

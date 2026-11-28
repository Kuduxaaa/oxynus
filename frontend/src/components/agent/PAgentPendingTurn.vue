<script setup lang="ts">
/**
 * A message on its way to Phantom: shown at once, "Sending…" until it
 * is stored; if the request failed, Retry sends it again with the same
 * idempotency key (it is stored once) or Discard drops it.
 */

import type { PendingSend } from '@/utils/agent/outbox'
import { maskText } from '@/utils/secrets'
import PAgentRefChip from './PAgentRefChip.vue'
import './agent-turn.css'

interface Props {
  pending: PendingSend
}

defineProps<Props>()

const emit = defineEmits<{ retry: []; discard: [] }>()
</script>

<template>
  <article class="p-turn p-turn--user" :class="{ 'is-failed': pending.state !== 'sending', 'is-sending': pending.state === 'sending' }" aria-label="Your message, not stored yet">
    <div class="p-turn__body">{{ maskText(pending.input.content) }}</div>

    <div v-if="pending.input.refs?.length" class="p-turn__refs">
      <PAgentRefChip v-for="item in pending.input.refs" :key="`${item.kind}:${item.id}`" :item="item" />
    </div>

    <p v-if="pending.state === 'sending'" class="p-turn__meta">Sending…</p>

    <p v-else class="p-turn__meta is-failed" role="alert">
      <span>Not sent · {{ pending.error }}</span>
      <button type="button" class="p-turn__link" @click="emit('retry')">Retry</button>
      <button type="button" class="p-turn__link" @click="emit('discard')">Discard</button>
    </p>
  </article>
</template>

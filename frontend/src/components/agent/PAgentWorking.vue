<script setup lang="ts">
/**
 * The agent is on it: an agent turn with a quiet pulse, "Working" and
 * the time since it took the message, until its next message arrives.
 * An external agent that stays silent for a while gets a hint: Claude
 * Code may be waiting in its own terminal for the user to allow a tool.
 * Announced once to assistive technology.
 */

import { useIntervalFn } from '@vueuse/core'
import { computed, ref } from 'vue'
import { elapsedLabel, type Working } from '@/utils/agent/working'
import PAgentTurnHead from './PAgentTurnHead.vue'

interface Props {
  working:  Working
  name:     string
  external: boolean
}

const props = defineProps<Props>()

const HINT_AFTER = 30_000

const now = ref<number>(Date.now())

useIntervalFn(() => { now.value = Date.now() }, 1000)

const elapsed = computed<string>(() => elapsedLabel(props.working.since, now.value))
const slow = computed<boolean>(() => props.external && now.value - (Date.parse(props.working.since ?? '') || now.value) > HINT_AFTER)
</script>

<template>
  <section class="p-tturn p-tturn--agent p-working" aria-live="polite">
    <PAgentTurnHead :name="name" :at="null" />

    <div class="p-working__line" role="status">
      <span class="p-working__dots" aria-hidden="true"><i /><i /><i /></span>
      <span>Working</span>
      <span v-if="elapsed" class="p-working__time">{{ elapsed }}</span>
    </div>

    <p v-if="slow" class="p-working__hint">
      Still nothing back. If {{ name }} runs in a terminal, it may be waiting there for you to allow a tool, such as phantom_reply.
    </p>
  </section>
</template>

<style scoped>
.p-working__line {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: var(--fg-muted);
}

.p-working__time {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-faint);
  font-variant-numeric: tabular-nums;
}

.p-working__dots {
  display: inline-flex;
  gap: 4px;
}

.p-working__dots i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  animation: p-working-pulse 1.2s var(--ease) infinite;
}

.p-working__dots i:nth-child(2) {
  animation-delay: 0.15s;
}

.p-working__dots i:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes p-working-pulse {
  0%, 80%, 100% {
    opacity: 0.25;
    transform: scale(0.8);
  }

  40% {
    opacity: 1;
    transform: scale(1);
  }
}

@media (prefers-reduced-motion: reduce) {
  .p-working__dots i {
    animation: none;
    opacity: 0.7;
  }
}

.p-working__hint {
  margin: 6px 0 0;
  max-width: 520px;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-faint);
}
</style>

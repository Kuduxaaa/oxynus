<script setup lang="ts">
/**
 * No agent can work in this vault yet: the two ways there will be, said
 * plainly. An external agent connects today with a token; model
 * providers arrive in a later phase and are not faked here.
 */

import { useRouter } from 'vue-router'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'

interface Props {
  compact?: boolean
}

withDefaults(defineProps<Props>(), {
  compact: false,
})

const router = useRouter()
</script>

<template>
  <section class="p-agent-empty" :class="{ 'is-compact': compact }">
    <PIcon name="agent" :size="compact ? 22 : 28" class="p-agent-empty__icon" />
    <h2>No agent works in this vault yet</h2>
    <p>An agent talks with you here, sees what you are looking at by reference and acts through the same services you use, within the grants you give it.</p>

    <ol class="p-agent-empty__ways">
      <li>
        <strong>Connect an external agent</strong>
        <span>Create a token with the Bridge grants in Settings → Connections, then point your agent (Claude Code, Codex, your own client) at Phantom.</span>
        <PButton variant="accent" size="sm" @click="router.push({ path: '/settings', query: { section: 'tokens', new: '1' } })">Create a token</PButton>
      </li>
      <li class="is-later">
        <strong>Add a model provider</strong>
        <span>Talking to a model directly from Phantom comes in a later phase.</span>
        <PButton variant="ghost" size="sm" @click="router.push({ path: '/settings', query: { section: 'providers' } })">Read more</PButton>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.p-agent-empty {
  width: 100%;
  max-width: 560px;
  margin: 12vh auto 0;
  padding: 0 28px;
  animation: p-agent-empty-in var(--dur-slow) var(--ease-out);
}

.p-agent-empty.is-compact {
  margin-top: 32px;
  padding: 0 18px;
}

.p-agent-empty__icon {
  color: var(--fg-subtle);
}

.p-agent-empty h2 {
  margin: 14px 0 0;
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--fg);
}

.p-agent-empty.is-compact h2 {
  font-size: 17px;
}

.p-agent-empty p {
  margin: 8px 0 0;
  font-size: 13.5px;
  line-height: 1.6;
  color: var(--fg-subtle);
}

.p-agent-empty__ways {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 24px 0 0;
  padding: 0;
  list-style: none;
}

.p-agent-empty__ways li {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  padding: 14px 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-agent-empty__ways strong {
  font-size: 13.5px;
  color: var(--fg);
}

.p-agent-empty__ways span {
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--fg-subtle);
}

.p-agent-empty__ways li.is-later strong {
  color: var(--fg-muted);
}

@keyframes p-agent-empty-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .p-agent-empty {
    animation: none;
  }
}
</style>

<script setup lang="ts">
/**
 * Pill switch in the proxy header (capture, intercept).
 *
 * A status dot, the state in the default slot and the action on the
 * right. `on` lights the dot with a ping; `other` marks it as running
 * somewhere else.
 */

interface Props {
  on:        boolean
  other?:    boolean
  disabled?: boolean
  title:     string
  action:    string
}

withDefaults(defineProps<Props>(), {
  other:    false,
  disabled: false,
})

const emit = defineEmits<{ toggle: [] }>()
</script>

<template>
  <button
    type="button"
    class="p-proxy-head__capture"
    :class="{ 'is-on': on, 'is-other': other }"
    :disabled="disabled"
    :title="title"
    @click="emit('toggle')"
  >
    <span class="p-proxy-head__dot" />
    <slot />
    <span class="p-proxy-head__action">{{ action }}</span>
  </button>
</template>

<style scoped>
.p-proxy-head__capture {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 30px;
  padding: 0 4px 0 12px;
  border-radius: var(--r-full);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
  color: var(--fg-muted);
  transition:
    background-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.p-proxy-head__capture:disabled {
  opacity: 0.6;
  cursor: default;
}

.p-proxy-head__capture.is-on {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
  color: var(--fg);
}

.p-proxy-head__dot {
  position: relative;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.is-other .p-proxy-head__dot {
  background: var(--warn);
}

.is-on .p-proxy-head__dot {
  background: var(--accent);
}

.is-on .p-proxy-head__dot::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 1px solid var(--accent);
  animation: p-proxy-ping 2.4s var(--ease-out) infinite;
}

.p-proxy-head__action {
  height: 22px;
  display: inline-flex;
  align-items: center;
  padding: 0 9px;
  border-radius: var(--r-full);
  background: rgba(255, 255, 255, 0.07);
  font-size: 11.5px;
  font-weight: 500;
  color: var(--fg);
}

@keyframes p-proxy-ping {
  0% {
    transform: scale(0.6);
    opacity: 0.7;
  }

  100% {
    transform: scale(1.7);
    opacity: 0;
  }
}
</style>

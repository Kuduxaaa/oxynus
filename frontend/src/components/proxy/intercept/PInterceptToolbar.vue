<script setup lang="ts">
/**
 * Intercept toolbar: the interception switch (independent of starting and
 * stopping the proxy), what to hold, the rules button with the number of
 * active rules, and Forward all while anything is held.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { InterceptOptionKey } from '@/composables/useInterceptQueue'
import { useInterceptStore } from '@/stores/intercept'
import { useProxyStore } from '@/stores/proxy'

const emit = defineEmits<{
  toggle:       [key: InterceptOptionKey]
  rules:        []
  'release-all': []
}>()

const intercept = useInterceptStore()
const proxy = useProxyStore()

const HOLD_OPTIONS: { key: Exclude<InterceptOptionKey, 'enabled'>; label: string }[] = [
  { key: 'requests',      label: 'Requests' },
  { key: 'responses',     label: 'Responses' },
  { key: 'in_scope_only', label: 'In scope only' },
  { key: 'block_out_of_scope', label: 'Block out of scope' },
]

const activeRules = computed<number>(() => intercept.options?.rules?.filter((rule) => rule.enabled).length ?? 0)
</script>

<template>
  <div class="p-intercept__toolbar">
    <button
      type="button"
      class="p-intercept__switch"
      :class="{ 'is-on': intercept.enabled }"
      role="switch"
      :aria-checked="intercept.enabled"
      :disabled="!intercept.options"
      @click="emit('toggle', 'enabled')"
    >
      <span class="p-intercept__track"><span class="p-intercept__thumb" /></span>
      Intercept {{ intercept.enabled ? 'on' : 'off' }}
    </button>

    <div class="p-intercept__chips" role="group" aria-label="What to hold">
      <button
        v-for="option in HOLD_OPTIONS"
        :key="option.key"
        type="button"
        class="p-intercept__chip"
        :class="{ 'is-on': intercept.options?.[option.key] }"
        :aria-pressed="Boolean(intercept.options?.[option.key])"
        :disabled="!intercept.options"
        @click="emit('toggle', option.key)"
      >
        <PIcon v-if="intercept.options?.[option.key]" name="check" :size="12" />
        {{ option.label }}
      </button>
    </div>

    <button type="button" class="p-intercept__chip" :disabled="!intercept.options" @click="emit('rules')">
      <PIcon name="filter" :size="12" />
      Rules
      <span v-if="activeRules" class="p-intercept__rules-count">
        {{ activeRules }}
      </span>
    </button>

    <span class="p-intercept__spacer" />

    <span v-if="!proxy.capturingHere && intercept.enabled" class="p-intercept__warn">Start capture to hold traffic</span>

    <PButton v-if="intercept.held.length" variant="secondary" @click="emit('release-all')">
      Forward all <span class="p-intercept__count">{{ intercept.held.length }}</span>
    </PButton>
  </div>
</template>

<style scoped>
.p-intercept__toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 56px;
  flex-shrink: 0;
  padding: 0 14px 0 16px;
  border-bottom: 1px solid var(--line);
}

.p-intercept__switch {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 34px;
  padding: 0 14px 0 8px;
  border-radius: var(--r-full);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 13px;
  font-weight: 500;
  color: var(--fg-muted);
  transition:
    background-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease),
    color var(--dur) var(--ease);
}

.p-intercept__switch.is-on {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
  color: var(--fg);
}

.p-intercept__track {
  position: relative;
  width: 32px;
  height: 18px;
  border-radius: 9px;
  background: var(--fill-5);
  transition: background-color var(--dur) var(--ease);
}

.is-on .p-intercept__track {
  background: var(--accent);
}

.p-intercept__thumb {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--knob);
  box-shadow: 0 1px 2px var(--shade-3);
  transition: transform 260ms cubic-bezier(0.34, 1.4, 0.64, 1);
}

.is-on .p-intercept__thumb {
  transform: translateX(14px);
}

.p-intercept__chips {
  display: flex;
  gap: 6px;
}

.p-intercept__chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 12px;
  border-radius: var(--r-full);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12.5px;
  color: var(--fg-subtle);
  transition:
    background-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease),
    color var(--dur) var(--ease);
}

.p-intercept__chip:hover:not(:disabled) {
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg-muted);
}

.p-intercept__chip.is-on {
  background: var(--active);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg);
}

.p-intercept__rules-count {
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: var(--accent-soft);
  font-size: 11px;
  font-weight: 600;
  color: var(--accent);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.p-intercept__spacer {
  flex: 1;
}

.p-intercept__warn {
  font-size: 12.5px;
  color: var(--warn);
}

.p-intercept__count {
  min-width: 20px;
  height: 18px;
  padding: 0 6px;
  border-radius: 9px;
  background: var(--accent-solid);
  font-size: 11px;
  font-weight: 600;
  color: var(--on-solid);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

@media (max-width: 639.98px) {
  .p-intercept__toolbar {
    overflow-x: auto;
    scrollbar-width: none;
    padding: 0 12px;
  }

  .p-intercept__toolbar > * {
    flex-shrink: 0;
    white-space: nowrap;
  }
}
</style>

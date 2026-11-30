<script setup lang="ts">
/**
 * How fast and how carefully requests go out: concurrency, rate, jitter,
 * timeout, retries on network errors, how many answers in a row refusing
 * the session pause the attack (0: never), redirects and Content-Length. The
 * ranges mirror the backend; values outside them are clamped.
 */

import PToggle from '@/components/atoms/PToggle.vue'
import type { AttackOptions } from '@/api/intruderTypes'
import type { AttackDraftState } from '@/composables/useAttackDraft'

interface Props {
  state: AttackDraftState
}

const props = defineProps<Props>()

interface NumberField {
  key:  'concurrency' | 'rate' | 'jitter_ms' | 'timeout' | 'retries' | 'auth_failures'
  label: string
  unit: string
  min:  number
  max:  number
  step: number
}

const FIELDS: NumberField[] = [
  { key: 'concurrency', label: 'Concurrency', unit: 'at once', min: 1,   max: 20,     step: 1 },
  { key: 'rate',        label: 'Rate',        unit: 'per second', min: 0.5, max: 50, step: 0.5 },
  { key: 'jitter_ms',   label: 'Jitter',      unit: 'ms',     min: 0,   max: 10_000, step: 50 },
  { key: 'timeout',     label: 'Timeout',     unit: 's',      min: 1,   max: 120,    step: 1 },
  { key: 'retries',     label: 'Retries',     unit: 'on network errors', min: 0, max: 5, step: 1 },
  { key: 'auth_failures', label: 'Pause after', unit: '401s in a row (0: never)', min: 0, max: 1000, step: 1 },
]

function setNumber(field: NumberField, value: string): void {
  const number = Number(value)

  if (!Number.isFinite(number)) {
    return
  }

  const clamped = Math.min(field.max, Math.max(field.min, number))

  props.state.draft.options = { ...props.state.draft.options, [field.key]: field.key === 'rate' ? clamped : Math.round(clamped) }
}

function setFlag(key: keyof Pick<AttackOptions, 'follow_redirects' | 'update_content_length'>, value: boolean): void {
  props.state.draft.options = { ...props.state.draft.options, [key]: value }
}
</script>

<template>
  <section class="p-attack-options">
    <h3>Options</h3>

    <div class="p-attack-options__grid">
      <label v-for="field in FIELDS" :key="field.key">
        <span>{{ field.label }}</span>
        <input
          type="number"
          :min="field.min"
          :max="field.max"
          :step="field.step"
          :value="state.draft.options[field.key]"
          :readonly="!state.editable.value"
          @change="setNumber(field, ($event.target as HTMLInputElement).value)"
        />
        <small>{{ field.unit }}</small>
      </label>
    </div>

    <div class="p-attack-options__flags">
      <label><PToggle :model-value="state.draft.options.follow_redirects" :disabled="!state.editable.value" @update:model-value="(value: boolean) => setFlag('follow_redirects', value)" /> Follow redirects (each hop checked against scope)</label>
      <label><PToggle :model-value="state.draft.options.update_content_length" :disabled="!state.editable.value" @update:model-value="(value: boolean) => setFlag('update_content_length', value)" /> Update Content-Length</label>
    </div>
  </section>
</template>

<style scoped>
.p-attack-options {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.p-attack-options h3 {
  margin: 0;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-attack-options__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
}

.p-attack-options__grid label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-attack-options__grid input {
  height: 32px;
  padding: 0 10px;
  border: 0;
  outline: none;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--fg);
}

.p-attack-options__grid small {
  font-size: 11px;
  color: var(--fg-faint);
}

.p-attack-options__flags {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.p-attack-options__flags label {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12.5px;
  color: var(--fg-muted);
}
</style>

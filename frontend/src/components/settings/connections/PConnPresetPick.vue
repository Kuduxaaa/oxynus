<script setup lang="ts">
/**
 * Preset choice above a grant matrix, bound to the grants with
 * `v-model`: picking a preset replaces the grants, and editing the
 * matrix by hand shows "Custom".
 */

import { computed } from 'vue'
import type { Grants, Preset } from '@/api/connectionsTypes'
import { matchPreset, normalize } from '@/utils/connections/grants'

interface Props {
  presets:   Preset[]
  disabled?: boolean
}

const props = withDefaults(defineProps<Props>(), { disabled: false })

const model = defineModel<Grants>({ required: true })

const current = computed<string | null>(() => matchPreset(model.value, props.presets)?.key ?? null)
</script>

<template>
  <div class="p-presets" role="radiogroup" aria-label="Preset">
    <button
      v-for="preset in presets"
      :key="preset.key"
      type="button"
      role="radio"
      class="p-presets__item"
      :class="{ 'is-on': current === preset.key }"
      :aria-checked="current === preset.key"
      :disabled="disabled"
      @click="model = normalize(preset.grants)"
    >
      <strong>{{ preset.label }}</strong>
      <span>{{ preset.description }}</span>
    </button>

    <div class="p-presets__item is-custom" :class="{ 'is-on': current === null }" aria-live="polite">
      <strong>Custom</strong>
      <span>{{ current === null ? 'Edited by hand in the matrix below.' : 'Change any cell below to customise.' }}</span>
    </div>
  </div>
</template>

<style scoped>
.p-presets {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 8px;
}

.p-presets__item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  border-radius: var(--r-2);
  box-shadow: inset 0 0 0 1px var(--line);
  text-align: left;
  transition: box-shadow var(--dur-fast) var(--ease), background var(--dur-fast) var(--ease);
}

button.p-presets__item:hover:not(:disabled) {
  background: var(--hover);
}

.p-presets__item.is-on {
  background: var(--selected);
  box-shadow: inset 0 0 0 1px var(--fg-faint);
}

.p-presets__item strong {
  font-size: 12.5px;
  font-weight: 600;
}

.p-presets__item span {
  font-size: 11.5px;
  line-height: 1.45;
  color: var(--fg-faint);
}

.p-presets__item.is-custom {
  box-shadow: inset 0 0 0 1px var(--line-soft);
}

.p-presets__item:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
}
</style>

<script setup lang="ts">
/**
 * Resource × action grant matrix, bound with `v-model`. Only actions that
 * apply to a resource can be switched; the rest show a dash. Each cell is
 * a checkbox button, so the matrix works from the keyboard.
 */

import type { Grants } from '@/api/connectionsTypes'
import { ACTIONS, RESOURCE_LABELS, RESOURCES, allows, cellLabel, toggle } from '@/utils/connections/grants'

interface Props {
  applicable: Grants
  disabled?:  boolean
}

const props = withDefaults(defineProps<Props>(), { disabled: false })

const model = defineModel<Grants>({ required: true })

/**
 * Switch one action.
 */
function flip(resource: string, action: string): void {
  model.value = toggle(model.value, props.applicable, resource, action)
}
</script>

<template>
  <div class="p-grants" role="table" aria-label="Grants per resource and action">
    <div class="p-grants__row p-grants__row--head" role="row">
      <span role="columnheader">Resource</span>
      <span v-for="action in ACTIONS" :key="action" role="columnheader">{{ action }}</span>
    </div>

    <div v-for="resource in RESOURCES" :key="resource" class="p-grants__row" role="row">
      <span class="p-grants__resource" role="rowheader">
        <strong>{{ RESOURCE_LABELS[resource].label }}</strong>
        <small>{{ RESOURCE_LABELS[resource].hint }}</small>
      </span>

      <span v-for="action in ACTIONS" :key="action" role="cell">
        <button
          v-if="applicable[resource]?.includes(action)"
          type="button"
          role="checkbox"
          class="p-grants__cell"
          :class="{ 'is-on': allows(model, resource, action), 'is-risky': resource === 'sensitive' || action === 'execute' || action === 'delete' }"
          :aria-checked="allows(model, resource, action)"
          :aria-label="cellLabel(resource, action)"
          :title="cellLabel(resource, action)"
          :disabled="disabled"
          @click="flip(resource, action)"
        >
          <svg v-if="allows(model, resource, action)" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 6.2 5 8.5l4.5-5" /></svg>
        </button>
        <span v-else class="p-grants__na" aria-label="Not applicable">–</span>
      </span>
    </div>
  </div>
</template>

<style scoped>
.p-grants {
  display: flex;
  flex-direction: column;
  border-radius: var(--r-3);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow-x: auto;
}

.p-grants__row {
  display: grid;
  grid-template-columns: minmax(180px, 1fr) repeat(6, 58px);
  align-items: center;
  min-height: 42px;
  min-width: 548px;
  padding: 0 12px;
}

.p-grants__row + .p-grants__row {
  box-shadow: inset 0 1px 0 var(--line-soft);
}

.p-grants__row > span:not(.p-grants__resource) {
  display: flex;
  justify-content: center;
}

.p-grants__row--head {
  min-height: 32px;
  background: var(--surface-3);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-grants__resource {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 6px 0;
  min-width: 0;
}

.p-grants__resource strong {
  font-size: 12.5px;
  font-weight: 500;
}

.p-grants__resource small {
  font-size: 11px;
  color: var(--fg-faint);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-grants__cell {
  width: 20px;
  height: 20px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-1);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  transition: background var(--dur-fast) var(--ease), box-shadow var(--dur-fast) var(--ease);
}

.p-grants__cell:hover:not(:disabled) {
  box-shadow: inset 0 0 0 1px var(--fg-faint);
}

.p-grants__cell.is-on {
  background: var(--fg);
  box-shadow: none;
}

.p-grants__cell.is-on.is-risky {
  background: var(--accent);
}

.p-grants__cell svg {
  width: 12px;
  height: 12px;
  fill: none;
  stroke: var(--bg);
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.p-grants__cell:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
}

.p-grants__na {
  color: var(--line-strong);
  font-size: 12px;
}
</style>

<script setup lang="ts">
/**
 * The request step of the visual builder: method, path template, attack
 * mode, payloads, headers and whether to stop at the first match.
 */

import PBuilderStep from '@/components/molecules/PBuilderStep.vue'
import PEditableList from '@/components/molecules/PEditableList.vue'
import PFormField from '@/components/atoms/PFormField.vue'
import PInput from '@/components/atoms/PInput.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { METHOD_OPTIONS, ATTACK_OPTIONS, type VisualBuilder } from '@/composables/useVisualBuilder'

interface Props {
  builder: VisualBuilder
}

const props = defineProps<Props>()

const { reqMethod, urlPath, attack, payloads, headers, stopAtFirst, addHeader, removeHeader, requestSummary } = props.builder
</script>

<template>
  <PBuilderStep :step="1" title="Request" :caption="requestSummary">
    <div class="p-vb__row p-vb__row--method">
      <PFormField label="Method">
        <PSelect v-model="reqMethod" :options="METHOD_OPTIONS" size="sm" />
      </PFormField>
      <PFormField label="Path template" hint="Variables like {{BaseURL}} and {{payload}} are substituted at scan time.">
        <PInput v-model="urlPath" mono size="sm" placeholder="{{BaseURL}}/path?param={{payload}}" />
      </PFormField>
    </div>

    <PFormField label="Attack mode">
      <PSelect v-model="attack" :options="ATTACK_OPTIONS" size="sm" />
    </PFormField>

    <PFormField label="Payloads">
      <template #action>
        <span class="p-vb__hint">{{ payloads.length }} value{{ payloads.length === 1 ? '' : 's' }}</span>
      </template>
      <PEditableList
        v-model="payloads"
        kind="plain"
        placeholder="New payload, e.g. ' OR 1=1--"
        add-label="payload"
      />
    </PFormField>

    <PFormField label="Headers">
      <template #action>
        <button type="button" class="p-vb__inline-btn" @click="addHeader">
          <PIcon name="plus" :size="11" /> Add header
        </button>
      </template>
      <div class="p-vb__headers">
        <div v-for="(h, i) in headers" :key="i" class="p-vb__header-row">
          <input
            v-model="h.key"
            class="p-vb__header-input p-vb__header-input--key"
            placeholder="Header"
          />
          <input
            v-model="h.value"
            class="p-vb__header-input p-vb__header-input--value"
            placeholder="Value"
          />
          <button
            type="button"
            class="p-vb__header-x"
            title="Remove header"
            @click="removeHeader(i)"
          ><PIcon name="close" :size="11" /></button>
        </div>
        <div v-if="!headers.length" class="p-vb__empty-line">No headers configured.</div>
      </div>
    </PFormField>

    <div class="p-vb__inline-toggle">
      <PToggle v-model="stopAtFirst" />
      <span class="p-vb__inline-toggle-label">Stop at first match</span>
      <span class="p-vb__inline-toggle-hint">Skip remaining payloads after the first hit per matcher.</span>
    </div>
  </PBuilderStep>
</template>

<style scoped>
.p-vb__row {
  display: grid;
  grid-template-columns: 180px 1fr;
  gap: 16px;
  align-items: start;
}

.p-vb__row--method {
  grid-template-columns: 140px 1fr;
}


.p-vb__hint {
  font-size: var(--t-xs);
  color: var(--fg-subtle);
  font-family: var(--font-mono);
}

.p-vb__inline-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 500;
  color: var(--accent);
  padding: 2px 6px;
  border-radius: var(--r-1);
}

.p-vb__inline-btn:hover {
  background: var(--accent-soft);
}

.p-vb__headers {
  display: grid;
  gap: 4px;
}

.p-vb__header-row {
  display: grid;
  grid-template-columns: 160px 1fr auto;
  gap: 4px;
  align-items: center;
}

.p-vb__header-input {
  background: var(--bg-sunken);
  border: 1px solid var(--line-soft);
  border-radius: var(--r-1);
  padding: 5px 8px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg);
  outline: none;
  transition:
    border-color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease);
}

.p-vb__header-input:hover {
  border-color: var(--line-strong);
}

.p-vb__header-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-soft);
}

.p-vb__header-input--key {
  color: var(--fg-muted);
}

.p-vb__header-x {
  color: var(--fg-subtle);
  padding: 4px;
  border-radius: var(--r-1);
}

.p-vb__header-x:hover {
  color: var(--err);
  background: var(--hover);
}

.p-vb__empty-line {
  font-size: 11px;
  color: var(--fg-faint);
  font-style: italic;
  padding: 6px 0;
}

.p-vb__inline-toggle {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: var(--bg-elev);
  border: 1px solid var(--line);
  border-radius: var(--r-2);
}

.p-vb__inline-toggle-label {
  font-size: var(--t-sm);
  color: var(--fg);
  font-weight: 500;
}

.p-vb__inline-toggle-hint {
  flex: 1;
  font-size: var(--t-xs);
  color: var(--fg-subtle);
}
</style>

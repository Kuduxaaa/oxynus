<script setup lang="ts">
/**
 * Ready-made workflows. Each card says what it does, the capabilities
 * it uses, where it comes from and what it needs; using one copies it
 * into the vault turned off, for you to review and turn on.
 */

import PButton from '@/components/atoms/PButton.vue'
import type { WorkflowTemplate } from '@/api/workflowTypes'

defineProps<{ templates: WorkflowTemplate[] }>()

const emit = defineEmits<{ use: [key: string] }>()
</script>

<template>
  <ul class="p-wft" aria-label="Templates">
    <li v-for="item in templates" :key="item.key">
      <h3>{{ item.name }}</h3>
      <p>{{ item.description }}</p>
      <dl>
        <dt>Uses</dt>
        <dd><code v-for="kind in item.capabilities" :key="kind">{{ kind }}</code></dd>
        <dt>Needs</dt>
        <dd>{{ item.requires.join(', ') }}</dd>
        <dt>Source</dt>
        <dd>{{ item.provenance }}</dd>
      </dl>
      <PButton size="sm" @click="emit('use', item.key)">Use this template</PButton>
    </li>
  </ul>
</template>

<style scoped>
.p-wft {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-wft li {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-wft h3 {
  margin: 0;
  font-size: 13.5px;
  font-weight: 600;
}

.p-wft p {
  flex: 1;
  margin: 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-muted);
}

.p-wft dl {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 4px 10px;
  margin: 0;
  font-size: 11.5px;
}

.p-wft dt {
  color: var(--fg-faint);
}

.p-wft dd {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 0;
  color: var(--fg-muted);
}

.p-wft code {
  padding: 0 5px;
  border-radius: 4px;
  background: var(--surface-1);
  font-family: var(--font-mono);
  font-size: 10.5px;
}

.p-wft .p-button {
  align-self: flex-start;
}
</style>

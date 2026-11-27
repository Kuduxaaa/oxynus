<script setup lang="ts">
/**
 * The matchers step of the visual builder: matcher cards (type, part,
 * negation, values) combined with AND or OR.
 */

import PBuilderStep from '@/components/molecules/PBuilderStep.vue'
import PEditableList from '@/components/molecules/PEditableList.vue'
import PFormField from '@/components/atoms/PFormField.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { TYPE_OPTIONS, PART_OPTIONS, type VisualBuilder } from '@/composables/useVisualBuilder'

interface Props {
  builder: VisualBuilder
}

const props = defineProps<Props>()

const { logic, matchers, addMatcher, removeMatcher, matcherSummary } = props.builder
</script>

<template>
  <PBuilderStep :step="2" title="Matchers" :caption="matcherSummary">
    <template #action>
      <div class="p-vb__logic">
        <button
          v-for="op in (['and', 'or'] as const)"
          :key="op"
          type="button"
          class="p-vb__logic-btn"
          :class="{ 'is-active': logic === op }"
          @click="logic = op"
        >{{ op.toUpperCase() }}</button>
      </div>
    </template>

    <div class="p-vb__matchers">
      <article
        v-for="m in matchers"
        :key="m.id"
        class="p-vb__matcher"
        :class="{ 'is-negative': m.negative }"
      >
        <header class="p-vb__matcher-head">
          <input v-model="m.title" class="p-vb__matcher-title" placeholder="Untitled matcher" />
          <button
            type="button"
            class="p-vb__matcher-x"
            title="Remove matcher"
            @click="removeMatcher(m.id)"
          ><PIcon name="close" :size="11" /></button>
        </header>

        <div class="p-vb__matcher-config">
          <PFormField label="Type">
            <PSelect v-model="m.type" :options="TYPE_OPTIONS" size="sm" />
          </PFormField>
          <PFormField label="Match against">
            <PSelect v-model="m.part" :options="PART_OPTIONS" size="sm" />
          </PFormField>
          <div class="p-vb__neg-toggle">
            <PToggle v-model="m.negative" />
            <span>Negative (reject if matches)</span>
          </div>
        </div>

        <PFormField :label="m.type === 'word' ? 'Words' : m.type === 'regex' ? 'Patterns' : 'Values'">
          <PEditableList
            v-model="m.patterns"
            :kind="m.type === 'word' ? 'word' : m.type === 'regex' ? 'regex' : 'plain'"
            :placeholder="m.type === 'regex' ? 'New regex pattern' : 'New value'"
            :add-label="m.type"
          />
        </PFormField>
      </article>

      <button type="button" class="p-vb__add-matcher" @click="addMatcher">
        <PIcon name="plus" :size="12" /> Add matcher
      </button>
    </div>
  </PBuilderStep>
</template>

<style scoped>
.p-vb__logic {
  display: inline-flex;
  border: 1px solid var(--line-strong);
  border-radius: var(--r-1);
  overflow: hidden;
}

.p-vb__logic-btn {
  padding: 4px 10px;
  font-size: 10.5px;
  font-weight: 600;
  font-family: var(--font-mono);
  letter-spacing: var(--tracking-label);
  color: var(--fg-subtle);
  background: var(--surface);
  transition:
    background var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-vb__logic-btn:hover {
  color: var(--fg);
}

.p-vb__logic-btn.is-active {
  background: var(--accent-soft);
  color: var(--accent);
}

.p-vb__matchers {
  display: grid;
  gap: 12px;
}

.p-vb__matcher {
  background: var(--bg-elev);
  border: 1px solid var(--line);
  border-radius: var(--r-2);
  border-left-width: 3px;
  border-left-color: var(--sev-medium);
  padding: 12px 14px;
  display: grid;
  gap: 12px;
  transition: border-color var(--dur-fast) var(--ease);
}

.p-vb__matcher.is-negative {
  border-left-color: var(--err);
}

.p-vb__matcher-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-vb__matcher-title {
  flex: 1;
  background: transparent;
  border: 0;
  border-bottom: 1px solid transparent;
  outline: none;
  font-size: var(--t-md);
  font-weight: 500;
  color: var(--fg);
  padding: 4px 2px;
  transition: border-color var(--dur-fast) var(--ease);
}

.p-vb__matcher-title:hover,
.p-vb__matcher-title:focus {
  border-bottom-color: var(--line-strong);
}

.p-vb__matcher-title:focus {
  border-bottom-color: var(--accent);
}

.p-vb__matcher-x {
  color: var(--fg-subtle);
  padding: 4px;
  border-radius: var(--r-1);
}

.p-vb__matcher-x:hover {
  color: var(--err);
  background: var(--hover);
}

.p-vb__matcher-config {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  align-items: end;
}

.p-vb__neg-toggle {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: var(--t-sm);
  color: var(--fg-muted);
  grid-column: 1 / -1;
}

.p-vb__add-matcher {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 10px;
  font-size: var(--t-sm);
  font-weight: 500;
  color: var(--fg-subtle);
  background: transparent;
  border: 1px dashed var(--line);
  border-radius: var(--r-2);
  transition:
    color var(--dur-fast) var(--ease),
    border-color var(--dur-fast) var(--ease),
    background var(--dur-fast) var(--ease);
}

.p-vb__add-matcher:hover {
  color: var(--fg);
  border-color: var(--accent);
  background: var(--accent-soft);
}
</style>

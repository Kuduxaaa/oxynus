<script setup lang="ts">
/**
 * Step one of a new report: the templates as a radio group of cards,
 * each listing its sections in order (required ones marked, excluded
 * ones faded) and the details it needs. Arrows move the choice, Enter
 * or a double click continues.
 */

import { nextTick, ref } from 'vue'
import type { ReportTemplate, ReportTemplateName } from '@/api/reportTypes'
import { metaLabel } from '@/utils/reports/details'

interface Props {
  templates: ReportTemplate[]
}

const props = defineProps<Props>()

const model = defineModel<ReportTemplateName>({ required: true })

const emit = defineEmits<{ confirm: [] }>()

const group = ref<HTMLElement | null>(null)

async function move(delta: number): Promise<void> {
  const index = props.templates.findIndex((template) => template.name === model.value)
  const next = props.templates[(index + delta + props.templates.length) % props.templates.length]

  if (next) {
    model.value = next.name
    await nextTick()
    group.value?.querySelector<HTMLElement>('[aria-checked="true"]')?.focus()
  }
}
</script>

<template>
  <div
    ref="group"
    class="p-template-pick"
    role="radiogroup"
    aria-label="Template"
    @keydown.down.prevent="move(1)"
    @keydown.right.prevent="move(1)"
    @keydown.up.prevent="move(-1)"
    @keydown.left.prevent="move(-1)"
  >
    <p v-if="!templates.length" class="p-template-pick__empty">Loading templates…</p>

    <button
      v-for="template in templates"
      :key="template.name"
      type="button"
      role="radio"
      class="p-template-pick__card"
      :class="{ 'is-on': model === template.name }"
      :aria-checked="model === template.name"
      :tabindex="model === template.name ? 0 : -1"
      @click="model = template.name"
      @dblclick="emit('confirm')"
      @keydown.enter.prevent="emit('confirm')"
    >
      <span class="p-template-pick__head">
        <strong>{{ template.title }}</strong>
        <span class="p-template-pick__audience">{{ template.audience }}</span>
      </span>

      <span class="p-template-pick__desc">{{ template.description }}</span>

      <ol class="p-template-pick__sections">
        <template v-for="(section, index) in template.sections" :key="index">
          <li :class="{ 'is-required': section.required, 'is-excluded': !section.included }">
            {{ section.title }}<span v-if="section.required" class="p-template-pick__req" aria-label="required">*</span>
            <span v-if="!section.included" class="p-template-pick__off">excluded</span>
          </li>
          <li v-if="section.kind === 'findings'" class="is-findings">one section per chosen finding</li>
        </template>
      </ol>

      <span class="p-template-pick__meta">Details: {{ template.required_meta.map(metaLabel).join(', ') }}</span>
    </button>
  </div>
</template>

<style scoped>
.p-template-pick {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  align-items: stretch;
  gap: 10px;
}

.p-template-pick__empty {
  grid-column: 1 / -1;
}

.p-template-pick__empty {
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-template-pick__card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    box-shadow var(--dur-fast) var(--ease);
}

.p-template-pick__card:hover {
  background: var(--surface-3);
}

.p-template-pick__card.is-on {
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--accent), 0 0 0 3px var(--accent-soft);
}

.p-template-pick__card:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--focus), 0 0 0 3px var(--accent-soft);
}

.p-template-pick__head {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.p-template-pick__head strong {
  font-size: 14px;
  color: var(--fg);
}

.p-template-pick__audience {
  margin-left: auto;
  font-size: 11px;
  text-transform: capitalize;
  color: var(--fg-faint);
}

.p-template-pick__desc {
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-subtle);
}

.p-template-pick__sections {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 4px 0 0;
  padding: 0 0 0 18px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--fg-faint);
}

.p-template-pick__sections .is-required {
  color: var(--fg-muted);
}

.p-template-pick__sections .is-excluded {
  color: var(--fg-faint);
  text-decoration: line-through;
  text-decoration-color: var(--line-strong);
}

.p-template-pick__sections .is-findings {
  list-style: '↳ ';
  font-style: italic;
}

.p-template-pick__req {
  margin-left: 2px;
  color: var(--accent);
}

.p-template-pick__off {
  margin-left: 6px;
  font-size: 10.5px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.p-template-pick__meta {
  font-size: 11.5px;
  color: var(--fg-faint);
}

@media (max-width: 639.98px) {
  .p-template-pick {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

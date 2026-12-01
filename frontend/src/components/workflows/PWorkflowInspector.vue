<script setup lang="ts">
/**
 * Configures the selected step: its id (renaming rewires the steps that
 * read from it), its parameters as the node declares them (choices for
 * enumerations, numbers within their bounds, text), how often it retries,
 * and where each input comes from. States plainly what the step does,
 * whether it changes data and whether it stops for your approval.
 */

import { computed } from 'vue'
import type { NodeSpec, ParamSchema, WorkflowProblem, WorkflowStep } from '@/api/workflowTypes'

const props = defineProps<{
  step:     WorkflowStep
  spec:     NodeSpec | undefined
  steps:    WorkflowStep[]
  problems: WorkflowProblem[]
}>()

const emit = defineEmits<{ 'update:steps': [steps: WorkflowStep[]] }>()

interface Field {
  name:     string
  label:    string
  kind:     'choice' | 'choices' | 'number' | 'text'
  options:  string[]
  min?:     number
  max?:     number
  required: boolean
}

function resolve(schema: ParamSchema | undefined): ParamSchema | undefined {
  if (!schema) {
    return undefined
  }

  const ref = schema.$ref ?? schema.anyOf?.find((item) => item.$ref || item.type !== 'null')?.$ref

  if (ref) {
    return props.spec?.params.$defs?.[ref.split('/').pop() ?? '']
  }

  return schema.anyOf?.find((item) => item.type !== 'null') ?? schema
}

const fields = computed<Field[]>(() => Object.entries(props.spec?.params.properties ?? {}).map(([name, raw]) => {
  const schema = resolve(raw) ?? raw
  const required = props.spec?.params.required?.includes(name) ?? false
  const label = name.replace(/_/g, ' ')

  if (schema.type === 'array') {
    const items = schema.items?.$ref ? props.spec?.params.$defs?.[schema.items.$ref.split('/').pop() ?? ''] : schema.items

    return { name, label, kind: 'choices', options: items?.enum ?? [], required }
  }

  if (schema.enum) {
    return { name, label, kind: 'choice', options: schema.enum, required }
  }

  if (schema.type === 'integer') {
    return { name, label, kind: 'number', options: [], min: schema.minimum, max: schema.maximum, required }
  }

  return { name, label, kind: 'text', options: [], required }
}))

const mine = computed<WorkflowProblem[]>(() => props.problems.filter((item) => item.step === props.step.id))

function value(name: string): unknown {
  const params = props.step.params ?? {}

  if (name in params) {
    return params[name]
  }

  return (resolve(props.spec?.params.properties?.[name]) ?? props.spec?.params.properties?.[name])?.default ?? props.spec?.params.properties?.[name]?.default
}

function patch(change: Partial<WorkflowStep>): void {
  emit('update:steps', props.steps.map((item) => (item.id === props.step.id ? { ...item, ...change } : item)))
}

function setParam(name: string, next: unknown): void {
  const params = { ...(props.step.params ?? {}) }

  if (next === '' || next === undefined || (Array.isArray(next) && !next.length)) {
    delete params[name]
  } else {
    params[name] = next
  }

  patch({ params })
}

function toggle(name: string, option: string): void {
  const current = (value(name) as string[] | undefined) ?? []

  setParam(name, current.includes(option) ? current.filter((item) => item !== option) : [...current, option])
}

function rename(next: string): void {
  const id = next.trim().toLowerCase()

  if (!id || id === props.step.id || props.steps.some((item) => item.id === id)) {
    return
  }

  const old = props.step.id

  emit('update:steps', props.steps.map((item) => ({
    ...(item.id === old ? { ...item, id } : item),
    inputs: Object.fromEntries(Object.entries(item.inputs ?? {}).map(([port, source]) => [port, source.startsWith(`${old}.`) ? `${id}.${source.slice(old.length + 1)}` : source])),
  })))
}
</script>

<template>
  <aside class="p-wfi" :aria-label="`Configure ${spec?.title ?? step.kind}`">
    <header>
      <h3>{{ spec?.title ?? step.kind }}</h3>
      <p>{{ spec?.description }}</p>
      <p class="p-wfi__facts">
        <span v-if="spec?.writes">Changes data · skipped in a dry run</span>
        <span v-else>Reads only</span>
        <span v-if="spec?.risk === 'approval'" class="is-warn">Stops for your approval</span>
        <span v-if="spec?.attended" class="is-warn">Only in runs you start</span>
      </p>
    </header>

    <label class="p-wfi__field">
      <span>Step id</span>
      <input :value="step.id" spellcheck="false" maxlength="32" @change="rename(($event.target as HTMLInputElement).value)">
    </label>

    <template v-for="field in fields" :key="field.name">
      <div v-if="field.kind === 'choices'" class="p-wfi__field" role="group" :aria-label="field.label">
        <span>{{ field.label }} <small>(none = all)</small></span>
        <div class="p-wfi__chips">
          <button v-for="option in field.options" :key="option" type="button" :aria-pressed="((value(field.name) as string[] | undefined) ?? []).includes(option)" @click="toggle(field.name, option)">{{ option.replace(/_/g, ' ') }}</button>
        </div>
      </div>

      <label v-else-if="field.kind === 'choice'" class="p-wfi__field">
        <span>{{ field.label }}</span>
        <select :value="value(field.name) as string" @change="setParam(field.name, ($event.target as HTMLSelectElement).value)">
          <option v-for="option in field.options" :key="option" :value="option">{{ option.replace(/_/g, ' ') }}</option>
        </select>
      </label>

      <label v-else-if="field.kind === 'number'" class="p-wfi__field">
        <span>{{ field.label }}</span>
        <input type="number" :min="field.min" :max="field.max" :value="value(field.name) as number" @change="setParam(field.name, Number(($event.target as HTMLInputElement).value))">
      </label>

      <label v-else class="p-wfi__field">
        <span>{{ field.label }}<small v-if="field.required"> required</small></span>
        <input :value="(value(field.name) as string | undefined) ?? ''" spellcheck="false" @change="setParam(field.name, ($event.target as HTMLInputElement).value)">
      </label>
    </template>

    <label class="p-wfi__field">
      <span>Retries</span>
      <select :value="String(step.retries ?? 0)" @change="patch({ retries: Number(($event.target as HTMLSelectElement).value) })">
        <option v-for="count in [0, 1, 2, 3]" :key="count" :value="String(count)">{{ count === 0 ? 'No retry' : `${count} ${count === 1 ? 'retry' : 'retries'}` }}</option>
      </select>
    </label>

    <dl v-if="spec?.inputs.length" class="p-wfi__inputs">
      <template v-for="port in spec.inputs" :key="port.name">
        <dt>{{ port.name }} <i>{{ port.type }}</i></dt>
        <dd>{{ step.inputs?.[port.name] ?? (port.optional ? 'not connected (optional)' : 'not connected') }}</dd>
      </template>
    </dl>

    <ul v-if="mine.length" class="p-wfi__problems" aria-label="Problems of this step">
      <li v-for="(item, index) in mine" :key="index">{{ item.message }}</li>
    </ul>
  </aside>
</template>

<style scoped>
.p-wfi {
  display: flex;
  flex-direction: column;
  gap: 14px;
  width: 280px;
  flex: none;
  padding: 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: auto;
}

.p-wfi h3 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.p-wfi header p {
  margin: 4px 0 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-muted);
}

.p-wfi__facts {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.p-wfi__facts span {
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--surface-1);
  font-size: 11px;
}

.p-wfi__facts .is-warn {
  background: color-mix(in srgb, var(--warning, #d9a441) 16%, transparent);
  color: var(--fg);
}

.p-wfi__field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 12px;
  color: var(--fg-muted);
}

.p-wfi__field small {
  color: var(--fg-faint);
}

.p-wfi__field input,
.p-wfi__field select {
  height: 30px;
  padding: 0 9px;
  border: 0;
  border-radius: var(--r-2);
  background: var(--surface-1);
  box-shadow: inset 0 0 0 1px var(--line);
  font: inherit;
  font-size: 12.5px;
  color: var(--fg);
}

.p-wfi__field input:focus-visible,
.p-wfi__field select:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: -1px;
}

.p-wfi__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.p-wfi__chips button {
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--surface-1);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 11.5px;
  color: var(--fg-muted);
}

.p-wfi__chips button[aria-pressed='true'] {
  background: color-mix(in srgb, var(--accent) 18%, transparent);
  box-shadow: inset 0 0 0 1px var(--accent);
  color: var(--fg);
}

.p-wfi__inputs {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 4px 10px;
  margin: 0;
  font-size: 12px;
}

.p-wfi__inputs dt {
  color: var(--fg-muted);
}

.p-wfi__inputs i {
  font-family: var(--font-mono);
  font-size: 10px;
  font-style: normal;
  color: var(--fg-faint);
}

.p-wfi__inputs dd {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg);
}

.p-wfi__problems {
  margin: 0;
  padding: 8px 10px 8px 24px;
  border-radius: var(--r-2);
  background: color-mix(in srgb, var(--danger, #d4655a) 12%, transparent);
  font-size: 12px;
  color: var(--fg);
}
</style>

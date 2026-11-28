<script setup lang="ts">
/**
 * What the signature is: its id, name, version and author, the severity
 * of the findings it reports, tags, description, and whether a scan stops
 * at its first match. The name gets the widest column, the version the
 * narrowest.
 */

import { computed } from 'vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import PBuilderCard from './PBuilderCard.vue'
import PBuilderValues from './PBuilderValues.vue'
import { flag, text, texts, type DocMap } from '@/utils/signatureDoc'
import { setFlag, setList, setText } from '@/utils/signatureEdits'

interface Props {
  doc:      DocMap
  readonly: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ change: [] }>()

const SEVERITIES = ['info', 'low', 'medium', 'high', 'critical'].map((value) => ({ value, label: value[0]!.toUpperCase() + value.slice(1) }))

const FIELDS = [
  { key: 'id',      label: 'Id',      mono: true },
  { key: 'name',    label: 'Name',    mono: false },
  { key: 'version', label: 'Version', mono: true },
  { key: 'author',  label: 'Author',  mono: false },
]

const severity = computed<string>({
  get: () => text(props.doc.severity).toLowerCase(),
  set: (value) => change(() => setText(props.doc, 'severity', value)),
})

function change(edit: () => void): void {
  edit()
  emit('change')
}
</script>

<template>
  <PBuilderCard title="Signature" hint="What it is and how its findings are reported.">
    <div class="p-bgrid is-meta">
      <label v-for="field in FIELDS" :key="field.key" class="p-bfield">
        <span>{{ field.label }}</span>
        <input
          :class="{ 'is-mono': field.mono }"
          :value="text(doc[field.key])"
          spellcheck="false"
          @input="change(() => setText(doc, field.key, ($event.target as HTMLInputElement).value))"
        />
      </label>
    </div>

    <div class="p-bfield">
      <span>Severity</span>
      <PSegmented v-model="severity" :options="SEVERITIES" label="Severity" :disabled="readonly" />
    </div>

    <label class="p-bfield">
      <span>Description</span>
      <textarea :value="text(doc.description)" @input="change(() => setText(doc, 'description', ($event.target as HTMLTextAreaElement).value, true))" />
    </label>

    <div class="p-bfield">
      <span>Tags</span>
      <PBuilderValues :values="texts(doc.tags)" label="tag" placeholder="sqli" @change="(values) => change(() => setList(doc, 'tags', values, true))" />
    </div>

    <div class="p-bfield is-row">
      <span>Stop the scan at the first match</span>
      <PToggle :model-value="flag(doc['stop-at-first-match'])" :disabled="readonly" aria-label="Stop the scan at the first match" @update:model-value="(value: boolean) => change(() => setFlag(doc, 'stop-at-first-match', value))" />
    </div>
  </PBuilderCard>
</template>


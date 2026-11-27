<script setup lang="ts">
/**
 * One capture rule written as a sentence: enabled switch, Record or Skip,
 * the field, an optional `not`, the operator and the value. Edits go
 * straight into the given rule, which belongs to the editor's draft.
 * Same look as intercept rules (`rule-editor.css`).
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { CaptureRule, CaptureRuleField, CaptureRuleOperator } from '@/api/captureTypes'

interface Props {
  rule: CaptureRule
}

defineProps<Props>()

const emit = defineEmits<{ remove: [] }>()

const FIELDS: { value: CaptureRuleField; label: string }[] = [
  { value: 'host',      label: 'Host' },
  { value: 'method',    label: 'Method' },
  { value: 'path',      label: 'Path' },
  { value: 'extension', label: 'Extension' },
  { value: 'mime',      label: 'Type' },
]

const OPERATORS: { value: CaptureRuleOperator; label: string }[] = [
  { value: 'one_of',      label: 'is one of' },
  { value: 'contains',    label: 'contains' },
  { value: 'equals',      label: 'equals' },
  { value: 'starts_with', label: 'starts with' },
  { value: 'ends_with',   label: 'ends with' },
  { value: 'wildcard',    label: 'matches wildcard' },
  { value: 'regex',       label: 'matches regex' },
]

/**
 * Example shown in the empty value field for the field and operator.
 */
function placeholder(rule: CaptureRule): string {
  if (rule.operator === 'regex') {
    return '^/api/v[0-9]+/'
  }

  if (rule.operator === 'one_of') {
    return rule.field === 'extension' ? 'png, jpg, woff2' : rule.field === 'method' ? 'OPTIONS, HEAD' : 'a, b, c'
  }

  return rule.operator === 'wildcard' ? '*.example.com' : 'value'
}
</script>

<template>
  <div class="p-rules__rule" :class="{ 'is-off': !rule.enabled }">
    <div class="p-rules__line">
      <button
        type="button"
        class="p-rules__switch"
        role="switch"
        :aria-checked="rule.enabled"
        :aria-label="rule.enabled ? 'Disable rule' : 'Enable rule'"
        @click="rule.enabled = !rule.enabled"
      >
        <span />
      </button>

      <select v-model="rule.action" class="p-rules__pick is-action" :class="`is-${rule.action}`" aria-label="Action">
        <option value="include">Record only</option>
        <option value="exclude">Skip</option>
      </select>

      <span class="p-rules__word">exchanges where</span>

      <button type="button" class="p-rules__remove" aria-label="Remove rule" @click="emit('remove')">
        <PIcon name="close" :size="13" />
      </button>
    </div>

    <div class="p-rules__line">
      <select v-model="rule.field" class="p-rules__pick" aria-label="Field">
        <option v-for="field in FIELDS" :key="field.value" :value="field.value">{{ field.label }}</option>
      </select>

      <button
        type="button"
        class="p-rules__not"
        :class="{ 'is-on': rule.negate }"
        :aria-pressed="rule.negate"
        title="Invert the match"
        @click="rule.negate = !rule.negate"
      >
        not
      </button>

      <select v-model="rule.operator" class="p-rules__pick" aria-label="Operator">
        <option v-for="operator in OPERATORS" :key="operator.value" :value="operator.value">{{ operator.label }}</option>
      </select>
    </div>

    <input
      v-model="rule.value"
      class="p-rules__input"
      :class="{ 'is-mono': rule.operator === 'regex' || rule.operator === 'wildcard' }"
      :placeholder="placeholder(rule)"
      aria-label="Value"
      spellcheck="false"
    />
  </div>
</template>

<style scoped src="./rule-editor.css"></style>

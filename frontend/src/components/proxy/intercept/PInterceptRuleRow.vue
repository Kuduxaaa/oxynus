<script setup lang="ts">
/**
 * One intercept rule written as a sentence: enabled switch, Hold or Skip,
 * what it applies to, the field (with a header name for header rules), an
 * optional `not`, the operator and the value. Edits go straight into the
 * given rule object, which belongs to the editor's local copy.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { InterceptRule } from '@/api/types'
import { RULE_FIELDS, RULE_OPERATORS, isResponseOnly, normalizeRuleField } from '@/utils/interceptQueue'

interface Props {
  rule: InterceptRule
}

defineProps<Props>()

const emit = defineEmits<{ remove: [] }>()

/**
 * Example shown in the empty value field for the chosen operator.
 */
function placeholder(rule: InterceptRule): string {
  if (rule.operator === 'regex') {
    return '^/api/v[0-9]+/'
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
        <option value="include">Hold</option>
        <option value="exclude">Skip</option>
      </select>

      <select v-model="rule.target" class="p-rules__pick" aria-label="Applies to" :disabled="isResponseOnly(rule.field)">
        <option value="request">requests</option>
        <option value="response">responses</option>
        <option value="both">both</option>
      </select>

      <span class="p-rules__word">where</span>

      <button type="button" class="p-rules__remove" aria-label="Remove rule" @click="emit('remove')">
        <PIcon name="close" :size="13" />
      </button>
    </div>

    <div class="p-rules__line">
      <select v-model="rule.field" class="p-rules__pick" aria-label="Field" @change="normalizeRuleField(rule)">
        <option v-for="field in RULE_FIELDS" :key="field.value" :value="field.value">{{ field.label }}</option>
      </select>

      <input
        v-if="rule.field === 'header'"
        v-model="rule.header_name"
        class="p-rules__input is-narrow"
        placeholder="Header name"
        aria-label="Header name"
        spellcheck="false"
      />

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
        <option v-for="operator in RULE_OPERATORS" :key="operator.value" :value="operator.value">{{ operator.label }}</option>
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

<style scoped>
.p-rules__rule {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  transition: opacity var(--dur) var(--ease);
}

.p-rules__rule.is-off {
  opacity: 0.55;
}

.p-rules__line {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.p-rules__pick,
.p-rules__input {
  height: 32px;
  padding: 0 10px;
  border: 0;
  outline: none;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: inherit;
  font-size: 12.5px;
  color: var(--fg);
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-rules__pick {
  cursor: pointer;
}

.p-rules__pick:focus,
.p-rules__input:focus {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-rules__pick.is-action {
  font-weight: 600;
}

.p-rules__pick.is-include {
  color: var(--accent);
}

.p-rules__pick.is-exclude {
  color: var(--fg-muted);
}

.p-rules__input {
  width: 100%;
}

.p-rules__input.is-narrow {
  width: 150px;
}

.p-rules__input.is-mono {
  font-family: var(--font-mono);
  font-size: 12px;
}

.p-rules__word {
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-rules__not {
  height: 28px;
  padding: 0 9px;
  border-radius: var(--r-full);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12px;
  color: var(--fg-faint);
  transition:
    background-color var(--dur) var(--ease),
    color var(--dur) var(--ease);
}

.p-rules__not.is-on {
  background: var(--sev-medium-bg);
  box-shadow: none;
  color: var(--warn);
}

.p-rules__switch {
  position: relative;
  width: 30px;
  height: 18px;
  flex-shrink: 0;
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.12);
  transition: background-color var(--dur) var(--ease);
}

.p-rules__switch[aria-checked='true'] {
  background: var(--accent);
}

.p-rules__switch span {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #fff;
  transition: transform 240ms cubic-bezier(0.34, 1.4, 0.64, 1);
}

.p-rules__switch[aria-checked='true'] span {
  transform: translateX(12px);
}

.p-rules__remove {
  width: 28px;
  height: 28px;
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-2);
  color: var(--fg-faint);
}

.p-rules__remove:hover {
  color: var(--err);
  background: var(--sev-critical-bg);
}
</style>

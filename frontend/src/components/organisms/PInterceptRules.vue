<script setup lang="ts">
/**
 * Editor for intercept rules, in the composer side panel.
 *
 * Each rule reads as a sentence: "Hold requests where Host contains
 * api." or "Skip responses where Type equals image/png". Rules are edited
 * on a local copy and saved as one ordered list; the backend validates
 * them (a bad regular expression, a response-only field on requests) and
 * its message names the rule. Holding happens only for items that match
 * no Skip rule and, when Hold rules exist, at least one of them.
 */

import { computed, ref, watch } from 'vue'
import PButton from '../atoms/PButton.vue'
import PIcon from '../atoms/PIcon.vue'
import PComposer from './PComposer.vue'
import type { InterceptRule, InterceptRuleField, InterceptRuleOperator } from '@/api/types'
import { useInterceptStore } from '@/stores/intercept'
import { useUiStore } from '@/stores/ui'

const open = defineModel<boolean>('open', { default: false })

const intercept = useInterceptStore()
const ui = useUiStore()

const FIELDS: { value: InterceptRuleField; label: string; responseOnly?: boolean }[] = [
  { value: 'host',   label: 'Host' },
  { value: 'method', label: 'Method' },
  { value: 'path',   label: 'Path' },
  { value: 'query',  label: 'Query' },
  { value: 'url',    label: 'URL' },
  { value: 'header', label: 'Header' },
  { value: 'body',   label: 'Body' },
  { value: 'status', label: 'Status', responseOnly: true },
  { value: 'mime',   label: 'Type',   responseOnly: true },
]

const OPERATORS: { value: InterceptRuleOperator; label: string }[] = [
  { value: 'contains',    label: 'contains' },
  { value: 'equals',      label: 'equals' },
  { value: 'starts_with', label: 'starts with' },
  { value: 'ends_with',   label: 'ends with' },
  { value: 'wildcard',    label: 'matches wildcard' },
  { value: 'regex',       label: 'matches regex' },
]

const draft = ref<InterceptRule[]>([])
const saving = ref<boolean>(false)

const saved = computed<InterceptRule[]>(() => intercept.options?.rules ?? [])

const dirty = computed<boolean>(() => JSON.stringify(draft.value) !== JSON.stringify(saved.value))

watch(open, (value) => {
  if (value) {
    draft.value = saved.value.map((rule) => ({ ...rule }))
  }
})

function addRule(): void {
  draft.value.push({
    id:          crypto.randomUUID(),
    enabled:     true,
    action:      'include',
    target:      'request',
    field:       'host',
    header_name: null,
    operator:    'contains',
    value:       '',
    negate:      false,
    note:        null,
  })
}

function removeRule(index: number): void {
  draft.value.splice(index, 1)
}

/**
 * Keep a rule valid while editing: response-only fields force the
 * response target, and the header name only exists for header rules.
 */
function onField(rule: InterceptRule): void {
  if (FIELDS.find((field) => field.value === rule.field)?.responseOnly) {
    rule.target = 'response'
  }

  if (rule.field !== 'header') {
    rule.header_name = null
  }
}

function responseOnly(rule: InterceptRule): boolean {
  return Boolean(FIELDS.find((field) => field.value === rule.field)?.responseOnly)
}

async function save(): Promise<void> {
  saving.value = true

  try {
    await intercept.saveRules(draft.value)
    ui.notify(draft.value.length ? `Saved ${draft.value.length} ${draft.value.length === 1 ? 'rule' : 'rules'}` : 'Rules cleared')
    open.value = false
  } catch (error) {
    ui.fail(error)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <PComposer
    v-model:open="open"
    title="Intercept rules"
    description="Choose what stops in Intercept. Items matching a Skip rule always pass. When Hold rules exist, only items matching one of them are held."
  >
    <div v-if="!draft.length" class="p-rules__empty">
      <p>No rules yet — every {{ intercept.options?.responses ? 'request and response' : 'request' }} that passes the scope option is held.</p>
    </div>

    <TransitionGroup name="p-rules__item" tag="div" class="p-rules">
      <div v-for="(rule, index) in draft" :key="rule.id" class="p-rules__rule" :class="{ 'is-off': !rule.enabled }">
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

          <select v-model="rule.target" class="p-rules__pick" aria-label="Applies to" :disabled="responseOnly(rule)">
            <option value="request">requests</option>
            <option value="response">responses</option>
            <option value="both">both</option>
          </select>

          <span class="p-rules__word">where</span>

          <button type="button" class="p-rules__remove" aria-label="Remove rule" @click="removeRule(index)">
            <PIcon name="close" :size="13" />
          </button>
        </div>

        <div class="p-rules__line">
          <select v-model="rule.field" class="p-rules__pick" aria-label="Field" @change="onField(rule)">
            <option v-for="field in FIELDS" :key="field.value" :value="field.value">{{ field.label }}</option>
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
            <option v-for="operator in OPERATORS" :key="operator.value" :value="operator.value">{{ operator.label }}</option>
          </select>
        </div>

        <input
          v-model="rule.value"
          class="p-rules__input"
          :class="{ 'is-mono': rule.operator === 'regex' || rule.operator === 'wildcard' }"
          :placeholder="rule.operator === 'regex' ? '^/api/v[0-9]+/' : rule.operator === 'wildcard' ? '*.example.com' : 'value'"
          aria-label="Value"
          spellcheck="false"
        />
      </div>
    </TransitionGroup>

    <button type="button" class="p-rules__add" @click="addRule">
      <PIcon name="plus" :size="14" />
      Add rule
    </button>

    <template #footer="{ close }">
      <PButton variant="ghost" :disabled="saving" @click="close">Cancel</PButton>
      <PButton variant="accent" :disabled="saving || !dirty" @click="save">{{ saving ? 'Saving…' : 'Save rules' }}</PButton>
    </template>
  </PComposer>
</template>

<style scoped>
.p-rules {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.p-rules__empty p {
  margin: 0;
  padding: 14px 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--fg-subtle);
}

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

.p-rules__add {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 40px;
  border-radius: var(--r-3);
  border: 1px dashed var(--line-strong);
  font-size: 13px;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    border-color var(--dur-fast) var(--ease);
}

.p-rules__add:hover {
  color: var(--fg);
  border-color: var(--fg-faint);
}

.p-rules__item-enter-active {
  transition:
    opacity 200ms var(--ease-out),
    transform 260ms var(--ease-out);
}

.p-rules__item-leave-active {
  transition:
    opacity 140ms var(--ease),
    transform 140ms var(--ease);
}

.p-rules__item-enter-from,
.p-rules__item-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>

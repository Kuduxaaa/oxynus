<script setup lang="ts">
/**
 * One side of a vault's scope (in or out) as removable chips with an add
 * field. The field checks the pattern as you type and says what it would
 * cover; the parent saves the change on the backend.
 */

import { computed, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { checkScopePattern, describePattern } from '@/utils/scopePatterns'

interface Props {
  title:       string
  tone:        'in' | 'out'
  patterns:    string[]
  placeholder: string
  busy:        boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{
  add:    [pattern: string]
  remove: [pattern: string]
}>()

const draft = ref<string>('')

const check = computed(() => (draft.value.trim() ? checkScopePattern(draft.value) : null))
const duplicate = computed<boolean>(() => Boolean(check.value && 'pattern' in check.value && props.patterns.includes(check.value.pattern)))

const hint = computed<string>(() => {
  if (!check.value) {
    return ''
  }

  if ('error' in check.value) {
    return check.value.error
  }

  return duplicate.value ? 'Already listed' : describePattern(check.value.pattern)
})

function add(): void {
  if (!check.value || 'error' in check.value || duplicate.value) {
    return
  }

  emit('add', check.value.pattern)
  draft.value = ''
}
</script>

<template>
  <div class="p-scope-list" :class="`is-${tone}`">
    <div class="p-scope-list__head">
      <span class="p-scope-list__dot" />
      <span class="p-scope-list__title">{{ title }}</span>
      <span class="p-scope-list__count">{{ patterns.length }}</span>
    </div>

    <TransitionGroup tag="ul" name="p-scope-chip" class="p-scope-list__chips">
      <li v-for="pattern in patterns" :key="pattern" :title="describePattern(pattern)">
        <span>{{ pattern }}</span>
        <button type="button" :aria-label="`Remove ${pattern}`" :disabled="busy" @click="emit('remove', pattern)">
          <PIcon name="close" :size="11" />
        </button>
      </li>
    </TransitionGroup>

    <form class="p-scope-list__add" :class="{ 'is-invalid': check && ('error' in check || duplicate) }" @submit.prevent="add">
      <PIcon name="plus" :size="12" />
      <input v-model="draft" type="text" spellcheck="false" autocomplete="off" :placeholder="placeholder" :aria-label="`Add to ${title.toLowerCase()}`" />
      <kbd v-if="check && 'pattern' in check && !duplicate">↵</kbd>
    </form>

    <p class="p-scope-list__hint">{{ hint || ' ' }}</p>
  </div>
</template>

<style scoped>
.p-scope-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

.p-scope-list__head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-scope-list__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--ok);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--ok) 18%, transparent);
}

.is-out .p-scope-list__dot {
  background: var(--err);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--err) 18%, transparent);
}

.p-scope-list__title {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--fg-muted);
}

.p-scope-list__count {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-faint);
}

.p-scope-list__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-scope-list__chips li {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  padding: 0 4px 0 10px;
  border-radius: var(--r-2);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
}

.p-scope-list__chips button {
  width: 20px;
  height: 20px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 5px;
  color: var(--fg-faint);
  opacity: 0;
  transition:
    opacity var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
  position: relative;
}

.p-scope-list__chips button::after {
  content: '';
  position: absolute;
  inset: -2px -2px;
}

.p-scope-list__chips li:hover button,
.p-scope-list__chips button:focus-visible {
  opacity: 1;
}

.p-scope-list__chips button:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-scope-list__add {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 34px;
  padding: 0 10px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  color: var(--fg-faint);
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-scope-list__add:focus-within {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-scope-list__add.is-invalid:focus-within {
  box-shadow: inset 0 0 0 1px var(--err);
}

.p-scope-list__add input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--fg);
}

.p-scope-list__add input::placeholder {
  color: var(--fg-faint);
}

.p-scope-list__add kbd {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-subtle);
}

.p-scope-list__hint {
  margin: -4px 0 0;
  min-height: 16px;
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-scope-list__add.is-invalid + .p-scope-list__hint {
  color: var(--err);
}

.p-scope-chip-enter-active,
.p-scope-chip-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease-out);
}

.p-scope-chip-enter-from,
.p-scope-chip-leave-to {
  opacity: 0;
  transform: scale(0.94);
}
</style>

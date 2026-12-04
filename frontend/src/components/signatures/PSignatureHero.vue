<script setup lang="ts">
/**
 * Top of a signature: name, severity, version, author and origin, the
 * active switch, and duplicate, delete (custom only, confirmed in place)
 * and new. Below, a quiet row of figures: executions, matches, success
 * rate, requests and matchers.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import type { SignatureTemplate } from '@/types'
import type { SignatureSummary } from '@/utils/signatureSummary'

interface Props {
  template:    SignatureTemplate
  summary:     SignatureSummary | null
  isUser:      boolean
  successRate: string
  toggling:    boolean
  duplicating: boolean
  deleting:    boolean
  canCopy:     boolean
}

const props = defineProps<Props>()

const confirming = defineModel<boolean>('confirming', { required: true })

const emit = defineEmits<{
  toggle:    [enabled: boolean]
  duplicate: []
  remove:    []
  create:    []
}>()

const figures = computed(() => [
  { label: 'Executions', value: props.template.execution_count.toLocaleString() },
  { label: 'Matched',    value: props.template.success_count.toLocaleString() },
  { label: 'Success',    value: `${props.successRate}%` },
  { label: 'Requests',   value: String(props.summary?.requests.length ?? '—') },
  { label: 'Matchers',   value: String(props.summary?.requests.reduce((sum, request) => sum + request.matchers.length, 0) ?? '—') },
])
</script>

<template>
  <header class="p-sig-hero">
    <div class="p-sig-hero__top">
      <div class="p-sig-hero__text">
        <span class="p-sig-hero__eyebrow">{{ template.category || 'custom' }} · {{ template.signature_id }}</span>
        <h1>{{ template.name }}</h1>
        <p>
          <span class="p-sig-hero__sev" :style="{ '--sev': `var(--sev-${template.severity})` }">{{ template.severity }}</span>
          <span class="p-sig-hero__mono">v{{ template.version }}</span>
          <template v-if="template.author"><span class="p-sig-hero__dot" /><span>by {{ template.author }}</span></template>
          <span class="p-sig-hero__dot" />
          <span>{{ isUser ? 'Custom' : 'Built-in · read-only' }}</span>
        </p>
      </div>

      <Transition name="p-sig-hero-swap" mode="out-in">
        <div v-if="confirming" key="confirm" class="p-sig-hero__actions">
          <span class="p-sig-hero__confirm">Delete this signature? Findings it produced are kept.</span>
          <PButton variant="ghost" :disabled="deleting" @click="confirming = false">Keep</PButton>
          <button type="button" class="p-sig-hero__danger" :disabled="deleting" @click="emit('remove')">Delete signature</button>
        </div>

        <div v-else key="actions" class="p-sig-hero__actions">
          <label class="p-sig-hero__active">
            <PToggle :model-value="template.is_active" :disabled="toggling" aria-label="Signature active" @update:model-value="(value: boolean) => emit('toggle', value)" />
            <span>{{ template.is_active ? 'Active' : 'Off' }}</span>
          </label>
          <PButton v-if="isUser" variant="ghost" @click="confirming = true">Delete</PButton>
          <PButton variant="ghost" :disabled="duplicating || !canCopy" @click="emit('duplicate')">
            <template #icon><PIcon name="copy" :size="12" /></template>
            Duplicate
          </PButton>
          <PButton variant="primary" @click="emit('create')">
            <template #icon><PIcon name="plus" :size="12" /></template>
            New
          </PButton>
        </div>
      </Transition>
    </div>

    <dl class="p-sig-hero__figures">
      <div v-for="figure in figures" :key="figure.label">
        <dt>{{ figure.label }}</dt>
        <dd>{{ figure.value }}</dd>
      </div>
    </dl>
  </header>
</template>

<style scoped>
.p-sig-hero {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.p-sig-hero__top {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.p-sig-hero__text {
  min-width: 0;
}

.p-sig-hero__eyebrow {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-sig-hero h1 {
  margin: 4px 0 0;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.15;
}

.p-sig-hero p {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin: 8px 0 0;
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-sig-hero__sev {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  text-transform: capitalize;
  color: var(--sev);
}

.p-sig-hero__sev::before {
  content: '';
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--sev);
}

.p-sig-hero__mono {
  font-family: var(--font-mono);
  font-size: 12px;
}

.p-sig-hero__dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.p-sig-hero__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-sig-hero__active {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-right: 6px;
  font-size: 12.5px;
  color: var(--fg-muted);
  cursor: pointer;
}

.p-sig-hero__confirm {
  max-width: 260px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--fg-subtle);
}

.p-sig-hero__danger {
  height: 30px;
  padding: 0 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--on-solid);
  background: var(--danger-solid);
}

.p-sig-hero__figures {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 4px;
  margin: 0;
}

.p-sig-hero__figures div {
  padding: 4px 16px 4px 0;
}

.p-sig-hero__figures dt {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-sig-hero__figures dd {
  margin: 4px 0 0;
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--fg);
}

.p-sig-hero-swap-enter-active,
.p-sig-hero-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease-out);
}

.p-sig-hero-swap-enter-from,
.p-sig-hero-swap-leave-to {
  opacity: 0;
  transform: translateX(6px);
}

@media (max-width: 639.98px) {
  .p-sig-hero__figures {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    row-gap: 14px;
  }
}
</style>

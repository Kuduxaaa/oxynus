<script setup lang="ts">
/**
 * A finding's CVSS: the vector, its score, version and whether the score
 * was computed or provided. Editing picks v3.1 base metrics with the
 * score computed as you choose (`utils/cvss`), or takes a v4.0 vector
 * with its score as provided. When the score's rating differs from the
 * finding's severity, one click applies it; severity is never changed
 * on its own.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import type { Finding, Severity } from '@/types'
import { baseScore31, parseVector, severityOf, V31_METRICS, vectorOf, type CvssVersion } from '@/utils/cvss'

interface Props {
  finding: Finding
  busy:    boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{
  save:     [change: { cvss_vector: string | null; cvss_score: string | null }]
  severity: [value: Severity]
}>()

const LABELS: Record<string, string> = {
  AV: 'Attack vector', AC: 'Attack complexity', PR: 'Privileges required', UI: 'User interaction',
  S: 'Scope', C: 'Confidentiality', I: 'Integrity', A: 'Availability',
}

const VERSIONS: { value: CvssVersion; label: string }[] = [{ value: '3.1', label: 'v3.1' }, { value: '4.0', label: 'v4.0' }]

const editing = ref<boolean>(false)
const version = ref<CvssVersion>('3.1')
const metrics = ref<Record<string, string>>({})
const vector40 = ref<string>('')
const score40 = ref<string>('')

const draftVector = computed<string>(() => (version.value === '3.1' ? vectorOf('3.1', metrics.value) : vector40.value.trim()))
const parsed = computed(() => parseVector(draftVector.value))
const draftScore = computed<number | null>(() => {
  if (!parsed.value.value) return null
  if (parsed.value.value.version === '3.1') return baseScore31(parsed.value.value.metrics)

  const value = Number(score40.value)

  return score40.value.trim() && value >= 0 && value <= 10 ? Math.round(value * 10) / 10 : null
})

const suggested = computed<Severity | null>(() => {
  const score = Number(props.finding.cvss_score)

  if (!props.finding.cvss_vector || Number.isNaN(score)) return null

  const rating = severityOf(score)
  const severity = (rating === 'none' ? 'INFO' : rating.toUpperCase()) as Severity

  return severity !== props.finding.severity ? severity : null
})

function start(): void {
  const current = props.finding.cvss_vector ? parseVector(props.finding.cvss_vector).value : null

  version.value = current?.version ?? '3.1'
  metrics.value = current?.version === '3.1' ? { ...current.metrics } : {}
  vector40.value = current?.version === '4.0' ? props.finding.cvss_vector ?? '' : ''
  score40.value = current?.version === '4.0' ? props.finding.cvss_score ?? '' : ''
  editing.value = true
}

function save(): void {
  if (draftScore.value === null) return

  emit('save', { cvss_vector: draftVector.value, cvss_score: version.value === '4.0' ? draftScore.value.toFixed(1) : null })
  editing.value = false
}

function clear(): void {
  emit('save', { cvss_vector: null, cvss_score: null })
  editing.value = false
}
</script>

<template>
  <section class="p-cvss">
    <h3>CVSS</h3>

    <div v-if="!editing" class="p-cvss__current">
      <template v-if="finding.cvss_vector">
        <strong>{{ finding.cvss_score }}</strong>
        <code>{{ finding.cvss_vector }}</code>
        <small>v{{ finding.cvss_version }} · {{ finding.cvss_source === 'computed' ? 'computed from the vector' : 'score as provided' }}</small>
      </template>
      <span v-else class="p-cvss__none">{{ finding.cvss_score ? `${finding.cvss_score} (no vector)` : 'No vector' }}</span>
      <PButton variant="ghost" size="sm" :disabled="busy" @click="start">{{ finding.cvss_vector ? 'Edit' : 'Score' }}</PButton>
      <PButton v-if="suggested" variant="ghost" size="sm" :disabled="busy" @click="emit('severity', suggested)">Set severity to {{ suggested.toLowerCase() }}</PButton>
    </div>

    <form v-else class="p-cvss__editor" @submit.prevent="save" @keydown.esc.stop="editing = false">
      <PSegmented v-model="version" :options="VERSIONS" label="CVSS version" />

      <template v-if="version === '3.1'">
        <div v-for="(values, key) in V31_METRICS" :key="key" class="p-cvss__metric">
          <span>{{ LABELS[key] }}</span>
          <PSegmented :model-value="metrics[key] ?? ''" :options="values.map((value) => ({ value, label: value }))" :label="LABELS[key] ?? key" @update:model-value="(value: string) => (metrics = { ...metrics, [key]: value })" />
        </div>
      </template>

      <template v-else>
        <label class="p-cvss__field">
          <span>Vector</span>
          <input v-model="vector40" spellcheck="false" placeholder="CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N" />
        </label>
        <label class="p-cvss__field is-score">
          <span>Score (from a v4.0 calculator)</span>
          <input v-model="score40" inputmode="decimal" maxlength="4" />
        </label>
      </template>

      <footer>
        <span class="p-cvss__draft">
          <template v-if="draftScore !== null"><strong>{{ draftScore.toFixed(1) }}</strong> {{ severityOf(draftScore) }}</template>
          <template v-else>{{ parsed.error ?? 'Enter the score' }}</template>
        </span>
        <PButton v-if="finding.cvss_vector" variant="ghost" size="sm" type="button" @click="clear">Remove</PButton>
        <PButton variant="ghost" size="sm" type="button" @click="editing = false">Cancel</PButton>
        <PButton variant="accent" size="sm" type="submit" :disabled="draftScore === null || busy">Save</PButton>
      </footer>
    </form>
  </section>
</template>

<style scoped src="./finding-cvss.css"></style>

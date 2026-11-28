<script setup lang="ts">
/**
 * Provider usage: the tokens each provider reported (actual) next to
 * the cost estimated from the pricing you configured, never mixed; calls
 * without pricing are counted, not guessed. Per provider, per day and
 * per conversation for the chosen period.
 */

import { computed, onMounted, ref, watch } from 'vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import { t, tn } from '@/i18n'
import { useProvidersStore } from '@/stores/providers'
import { formatNumber } from '@/i18n/format'
import { formatEstimate, formatTokens } from '@/utils/connections/providers'
import '../connections.css'
import './providers.css'
import './usage.css'

const providers = useProvidersStore()

const days = ref<'1' | '7' | '30'>('30')
const view = ref<'by_provider' | 'by_day' | 'by_conversation'>('by_provider')

const periods = computed(() => [
  { value: '1' as const,  label: t('connections.providers.usage.today') },
  { value: '7' as const,  label: tn('connections.providers.usage.days', 7) },
  { value: '30' as const, label: tn('connections.providers.usage.days', 30) },
])

const views = computed(() => [
  { value: 'by_provider' as const,     label: t('connections.providers.usage.byProvider') },
  { value: 'by_day' as const,          label: t('connections.providers.usage.byDay') },
  { value: 'by_conversation' as const, label: t('connections.providers.usage.byConvo') },
])

const totals = computed(() => providers.usage?.totals)
const rows = computed(() => providers.usage?.[view.value] ?? [])

onMounted(() => void providers.loadUsage(Number(days.value)))
watch(days, (value) => void providers.loadUsage(Number(value)))
</script>

<template>
  <section class="p-conn-card" :aria-label="t('connections.providers.usage.title')">
    <div class="p-conn-head">
      <div>
        <h2>{{ t('connections.providers.usage.title') }}</h2>
        <p>{{ t('connections.providers.usage.intro') }}</p>
      </div>
      <PSegmented v-model="days" :options="periods" :label="t('connections.providers.usage.period')" />
    </div>

    <div v-if="totals" class="p-prov-usage">
      <div class="p-prov-stat">
        <span>{{ t('connections.providers.usage.actual') }}</span>
        <strong>{{ formatTokens(totals.input_tokens + totals.output_tokens) }}</strong>
        <small>{{ tn('connections.providers.usage.line', totals.calls, { input: formatTokens(totals.input_tokens), output: formatTokens(totals.output_tokens) }) }}</small>
      </div>

      <div class="p-prov-stat">
        <span>{{ t('connections.providers.usage.estimated') }}</span>
        <strong>{{ formatEstimate(totals.estimated_cost) }}</strong>
        <small>{{ totals.unpriced_calls ? tn('connections.providers.usage.unpriced', totals.unpriced_calls) : t('connections.providers.usage.allPriced') }}</small>
      </div>
    </div>

    <template v-if="totals?.calls">
      <PSegmented v-model="view" :options="views" :label="t('connections.providers.usage.groupBy')" />

      <table class="p-prov-table">
        <thead>
          <tr><th>{{ views.find((item) => item.value === view)?.label }}</th><th>{{ t('connections.providers.usage.calls') }}</th><th>{{ t('connections.providers.usage.in') }}</th><th>{{ t('connections.providers.usage.out') }}</th><th>{{ t('connections.providers.usage.estimate') }}</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.key">
            <td>{{ row.label }}</td>
            <td>{{ formatNumber(row.calls) }}</td>
            <td>{{ formatTokens(row.input_tokens) }}</td>
            <td>{{ formatTokens(row.output_tokens) }}</td>
            <td>{{ formatEstimate(row.estimated_cost) }}</td>
          </tr>
        </tbody>
      </table>
    </template>

    <p v-else class="p-conn-meta">{{ t('connections.providers.usage.empty') }}</p>
  </section>
</template>

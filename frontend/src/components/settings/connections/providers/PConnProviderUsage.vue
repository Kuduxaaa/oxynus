<script setup lang="ts">
/**
 * Provider usage: the tokens each provider reported (actual) next to
 * the cost estimated from the pricing you configured, never mixed; calls
 * without pricing are counted, not guessed. Per provider, per day and
 * per conversation for the chosen period.
 */

import { computed, onMounted, ref, watch } from 'vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import { useProvidersStore } from '@/stores/providers'
import { formatEstimate, formatTokens } from '@/utils/connections/providers'
import '../connections.css'
import './providers.css'
import './usage.css'

const providers = useProvidersStore()

const days = ref<'1' | '7' | '30'>('30')
const view = ref<'by_provider' | 'by_day' | 'by_conversation'>('by_provider')

const PERIODS = [
  { value: '1' as const, label: 'Today' },
  { value: '7' as const, label: '7 days' },
  { value: '30' as const, label: '30 days' },
]

const VIEWS = [
  { value: 'by_provider' as const, label: 'Provider' },
  { value: 'by_day' as const, label: 'Day' },
  { value: 'by_conversation' as const, label: 'Conversation' },
]

const totals = computed(() => providers.usage?.totals)
const rows = computed(() => providers.usage?.[view.value] ?? [])

onMounted(() => void providers.loadUsage(Number(days.value)))
watch(days, (value) => void providers.loadUsage(Number(value)))
</script>

<template>
  <section class="p-conn-card" aria-label="Usage">
    <div class="p-conn-head">
      <div>
        <h2>Usage</h2>
        <p>Tokens are what the providers reported. Costs are estimates from your pricing, shown apart.</p>
      </div>
      <PSegmented v-model="days" :options="PERIODS" label="Period" />
    </div>

    <div v-if="totals" class="p-prov-usage">
      <div class="p-prov-stat">
        <span>Actual tokens</span>
        <strong>{{ formatTokens(totals.input_tokens + totals.output_tokens) }}</strong>
        <small>{{ formatTokens(totals.input_tokens) }} in · {{ formatTokens(totals.output_tokens) }} out · {{ totals.calls }} calls</small>
      </div>

      <div class="p-prov-stat">
        <span>Estimated cost</span>
        <strong>{{ formatEstimate(totals.estimated_cost) }}</strong>
        <small>{{ totals.unpriced_calls ? `${totals.unpriced_calls} calls without pricing not included` : 'Every call priced' }}</small>
      </div>
    </div>

    <template v-if="totals?.calls">
      <PSegmented v-model="view" :options="VIEWS" label="Group by" />

      <table class="p-prov-table">
        <thead>
          <tr><th>{{ VIEWS.find((item) => item.value === view)?.label }}</th><th>Calls</th><th>In</th><th>Out</th><th>Estimated</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.key">
            <td>{{ row.label }}</td>
            <td>{{ row.calls }}</td>
            <td>{{ formatTokens(row.input_tokens) }}</td>
            <td>{{ formatTokens(row.output_tokens) }}</td>
            <td>{{ formatEstimate(row.estimated_cost) }}</td>
          </tr>
        </tbody>
      </table>
    </template>

    <p v-else class="p-conn-meta">No provider calls in this period.</p>
  </section>
</template>

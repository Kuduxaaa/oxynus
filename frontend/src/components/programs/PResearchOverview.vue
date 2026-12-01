<script setup lang="ts">
/**
 * Research across programs, the **Research** section of the Programs
 * page: every program with a vault (last activity, findings by status,
 * report drafts, your notes) and your outcomes from your accounts' own
 * data (reports by the platform's states, accepted and duplicates, and
 * the rewards the platforms recorded as earned). Nothing here estimates
 * a reward: amounts are only what a platform reported.
 */

import { onMounted, ref } from 'vue'
import PTableStatus from '@/components/table/PTableStatus.vue'
import { bountyApi } from '@/api/resources'
import type { AccountEarnings, BountyAnalytics, ResearchOverviewRow } from '@/api/bountyTypes'
import { useBountyStore } from '@/stores/bounty'
import { useUiStore } from '@/stores/ui'
import { PROVIDER_LABEL } from '@/utils/bounty'
import { fmtRel } from '@/utils/time'

const emit = defineEmits<{ open: [programId: number] }>()

const rows = ref<ResearchOverviewRow[]>([])
const numbers = ref<BountyAnalytics | null>(null)
const loading = ref<boolean>(true)
const bounty = useBountyStore()
const ui = useUiStore()
const earnings = ref<Record<number, AccountEarnings>>({})

async function readEarnings(accountId: number): Promise<void> {
  try {
    earnings.value = { ...earnings.value, [accountId]: await bountyApi.earnings(accountId) }
  } catch (failure) {
    ui.fail(failure)
  }
}
const error = ref<string | null>(null)

function counts(value: Record<string, number>): string {
  return Object.entries(value).map(([key, count]) => `${count} ${key.replace(/_/g, ' ')}`).join(' · ') || '—'
}

function drafts(value: Record<string, number>): string {
  return [value.draft ? `${value.draft} in progress` : '', value.handed_off ? `${value.handed_off} handed off` : ''].filter(Boolean).join(' · ') || '—'
}

function money(amount: number, currency: string): string {
  return new Intl.NumberFormat(undefined, { style: 'currency', currency: currency.toUpperCase(), maximumFractionDigits: 0 }).format(amount)
}

async function load(): Promise<void> {
  loading.value = true

  try {
    const [overview, analytics] = await Promise.all([bountyApi.overview(), bountyApi.analytics()])

    rows.value = overview
    numbers.value = analytics
    error.value = null
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : String(failure)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="p-research">
    <section v-if="numbers" class="p-research__numbers" aria-label="Your outcomes">
      <div><span>Reports</span><strong>{{ numbers.reports }}</strong><small>{{ counts(numbers.by_state) }}</small></div>
      <div><span>Accepted</span><strong>{{ numbers.accepted }}</strong><small>triaged, resolved or unresolved on the platform</small></div>
      <div><span>Duplicates</span><strong>{{ numbers.duplicates }}</strong><small>as the platform closed them</small></div>
      <div>
        <span>Earned</span>
        <strong>{{ Object.entries(numbers.earned_totals).map(([key, amount]) => money(amount, key.split(':')[1] ?? 'usd')).join(' + ') || '—' }}</strong>
        <small>recorded by the platforms; never an estimate</small>
      </div>
    </section>

    <section v-if="bounty.accounts.some((account) => account.capabilities.includes('earnings'))" class="p-research__earnings" aria-label="Earnings">
      <div v-for="account in bounty.accounts.filter((item) => item.capabilities.includes('earnings'))" :key="account.id" class="p-research__account">
        <strong>{{ account.label }}</strong>
        <template v-if="earnings[account.id]">
          <span>Balance {{ money(earnings[account.id]!.balance ?? 0, 'usd') }} · {{ earnings[account.id]!.earnings.length }} recent earnings · {{ earnings[account.id]!.payouts.length }} payouts, as HackerOne recorded them</span>
          <ul>
            <li v-for="(item, index) in earnings[account.id]!.earnings.slice(0, 5)" :key="index">{{ money(item.amount ?? 0, 'usd') }}<template v-if="item.program"> · {{ item.program }}</template><template v-if="item.at"> · {{ new Date(item.at).toLocaleDateString() }}</template></li>
          </ul>
        </template>
        <button v-else type="button" class="p-research__read" @click="readEarnings(account.id)">Read earnings and payouts</button>
      </div>
    </section>

    <PTableStatus :loading="loading" :count="rows.length" :error="error" empty-title="No research yet" empty-hint="Make a vault from a program to see its research here." @retry="load">
      <table class="p-research__table">
        <thead>
          <tr><th>Program</th><th>Last activity</th><th>Findings</th><th>Reports</th><th>Your notes</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.program_id" tabindex="0" @click="emit('open', row.program_id)" @keydown.enter="emit('open', row.program_id)">
            <td><strong>{{ row.program_name }}</strong><small>{{ PROVIDER_LABEL[row.provider] ?? row.provider }} · {{ row.vault_name }}</small></td>
            <td>{{ row.last_activity ? fmtRel(new Date(row.last_activity)) : '—' }}</td>
            <td>{{ counts(row.findings) }}</td>
            <td>{{ drafts(row.drafts) }}</td>
            <td class="p-research__notes">{{ row.notes ?? '' }}</td>
          </tr>
        </tbody>
      </table>
    </PTableStatus>
  </div>
</template>

<style scoped>
.p-research {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.p-research__numbers {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 10px;
}

.p-research__numbers div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 14px 16px;
  border-radius: var(--r-2);
  background: var(--surface);
  box-shadow: inset 0 0 0 1px var(--line-soft);
}

.p-research__numbers span {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-research__numbers strong {
  font-size: 22px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--fg);
}

.p-research__numbers small {
  font-size: 11.5px;
  color: var(--fg-muted);
}

.p-research__earnings {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.p-research__account {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 14px;
  border-radius: var(--r-2);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-research__account strong {
  color: var(--fg);
  font-weight: 500;
}

.p-research__account ul {
  margin: 4px 0 0;
  padding-left: 16px;
}

.p-research__read {
  align-self: flex-start;
  font-size: 12.5px;
  color: var(--accent-text);
}

.p-research__table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.p-research__table th {
  padding: 8px 10px;
  border-bottom: 1px solid var(--line);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-align: left;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-research__table td {
  padding: 10px;
  border-bottom: 1px solid var(--line-soft);
  color: var(--fg-muted);
  vertical-align: top;
}

.p-research__table td strong {
  display: block;
  font-weight: 500;
  color: var(--fg);
}

.p-research__table td small {
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-research__table tbody tr {
  cursor: pointer;
}

.p-research__table tbody tr:hover,
.p-research__table tbody tr:focus-visible {
  background: var(--hover);
  outline: none;
}

.p-research__notes {
  max-width: 280px;
}
</style>

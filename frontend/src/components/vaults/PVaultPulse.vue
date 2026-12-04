<script setup lang="ts">
/**
 * The vault at a glance: one quiet row of figures (targets, findings with
 * their severity mix, captured requests and hosts, payload collections,
 * last activity). Each figure opens the module it counts.
 */

import { computed } from 'vue'
import { useRouter } from 'vue-router'
import type { Vault } from '@/types'
import { fmtRel } from '@/utils/time'

interface Props {
  vault:       Vault
  requests:    number
  hosts:       number
  collections: number
}

const props = defineProps<Props>()

const router = useRouter()

const SEVERITIES = ['critical', 'high', 'medium', 'low', 'info'] as const

const mix = computed(() => {
  const total = props.vault.stats.findings

  return SEVERITIES
    .map((sev) => ({ sev, count: props.vault.stats[sev], share: total ? (props.vault.stats[sev] / total) * 100 : 0 }))
    .filter((part) => part.count > 0)
})

interface Figure {
  label: string
  value: string
  sub?:  string
  to:    string
}

const figures = computed<Figure[]>(() => [
  { label: 'Targets',  value: props.vault.stats.targets.toLocaleString(), to: '/targets' },
  { label: 'Requests', value: props.requests.toLocaleString(), sub: `${props.hosts.toLocaleString()} ${props.hosts === 1 ? 'host' : 'hosts'}`, to: '/proxy' },
  { label: 'Payloads', value: props.collections.toLocaleString(), sub: props.collections === 1 ? 'collection' : 'collections', to: '/payloads' },
])
</script>

<template>
  <section class="p-pulse" aria-label="Vault overview">
    <button type="button" class="p-pulse__figure is-findings" @click="router.push('/findings')">
      <span class="p-pulse__label">Findings</span>
      <span class="p-pulse__value">{{ vault.stats.findings.toLocaleString() }}</span>
      <span v-if="mix.length" class="p-pulse__mix" aria-hidden="true">
        <span v-for="part in mix" :key="part.sev" :style="{ width: `${part.share}%`, background: `var(--sev-${part.sev})` }" />
      </span>
      <span v-else class="p-pulse__sub">None yet</span>
    </button>

    <button v-for="figure in figures" :key="figure.label" type="button" class="p-pulse__figure" @click="router.push(figure.to)">
      <span class="p-pulse__label">{{ figure.label }}</span>
      <span class="p-pulse__value">{{ figure.value }}</span>
      <span v-if="figure.sub" class="p-pulse__sub">{{ figure.sub }}</span>
    </button>

    <div class="p-pulse__figure is-static">
      <span class="p-pulse__label">Last activity</span>
      <span class="p-pulse__value is-text">{{ vault.last_activity ? fmtRel(vault.last_activity) : 'None yet' }}</span>
      <span v-if="vault.stats.scans_running" class="p-pulse__sub is-live">{{ vault.stats.scans_running }} running</span>
    </div>
  </section>
</template>

<style scoped>
.p-pulse {
  display: grid;
  grid-template-columns: 1.3fr repeat(4, 1fr);
  gap: 4px;
}

.p-pulse__figure {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  min-width: 0;
  padding: 14px 16px;
  border-radius: var(--r-3);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease);
}

.p-pulse__figure:not(.is-static):hover {
  background: var(--hover);
}

.p-pulse__label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-pulse__value {
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 600;
  letter-spacing: -0.02em;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
  color: var(--fg);
}

.p-pulse__value.is-text {
  font-size: 18px;
  line-height: 1.6;
}

.p-pulse__sub {
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-pulse__sub.is-live {
  color: var(--ok);
}

.p-pulse__mix {
  display: flex;
  gap: 2px;
  width: 100%;
  max-width: 180px;
  height: 5px;
  margin-top: 6px;
  border-radius: 999px;
  overflow: hidden;
}

.p-pulse__mix span {
  min-width: 4px;
  height: 100%;
}

@media (max-width: 1100px) {
  .p-pulse {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 639.98px) {
  .p-pulse {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 2px;
    padding: 4px;
    border-radius: var(--r-4);
    background: var(--surface-2);
    box-shadow: inset 0 0 0 1px var(--line);
  }

  .p-pulse__figure {
    padding: 10px 10px;
  }

  .p-pulse__label {
    font-size: 10px;
    letter-spacing: 0.04em;
  }

  .p-pulse__value {
    font-size: 21px;
  }

  .p-pulse__value.is-text {
    font-size: 14px;
    line-height: 1.5;
  }

  .p-pulse__sub {
    font-size: 11px;
  }
}
</style>

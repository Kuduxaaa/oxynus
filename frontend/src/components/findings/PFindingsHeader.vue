<script setup lang="ts">
/**
 * Top of the findings page: the vault, a quiet pulse row (total with its
 * severity mix, open, validated, reported), search, export of what is
 * shown (JSON, CSV or SARIF, under the export redaction policy), import,
 * possible duplicates to review, and recording a finding by hand.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Finding } from '@/types'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import type { FindingExportFormat } from '@/utils/findingExport'
import { findingTotals } from '@/utils/findingView'

interface Props {
  vaultName: string
  all:       Finding[]
  shown:     number
  canRecord: boolean
  duplicates?: number
  canReveal?:  boolean
  exporting?:  boolean
}

const props = withDefaults(defineProps<Props>(), { duplicates: 0, canReveal: false, exporting: false })

const query = defineModel<string>('query', { required: true })

const emit = defineEmits<{
  export: [format: FindingExportFormat, reveal: boolean]
  menu: []
  import: []
  record: []
  duplicates: []
}>()

const FORMATS: { format: FindingExportFormat; label: string }[] = [
  { format: 'json', label: 'JSON' },
  { format: 'csv', label: 'CSV' },
  { format: 'sarif', label: 'SARIF 2.1.0' },
]

const SEVERITIES = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'] as const

const totals = computed(() => findingTotals(props.all))

const mix = computed(() =>
  SEVERITIES
    .map((sev) => ({ sev: sev.toLowerCase(), count: props.all.filter((finding) => finding.severity === sev).length }))
    .filter((part) => part.count > 0),
)
</script>

<template>
  <header class="p-findings-head">
    <div class="p-findings-head__top">
      <div>
        <span class="p-findings-head__eyebrow">{{ vaultName }}</span>
        <h1>Findings</h1>
      </div>

      <div class="p-findings-head__actions">
        <PButton v-if="duplicates" variant="ghost" @click="emit('duplicates')">
          <template #icon><PIcon name="layers" :size="12" /></template>
          {{ duplicates }} possible {{ duplicates === 1 ? 'duplicate group' : 'duplicate groups' }}
        </PButton>
        <PButton variant="ghost" :disabled="!canRecord" @click="emit('import')">
          <template #icon><PIcon name="download" :size="12" /></template>
          Import
        </PButton>
        <DropdownMenu @update:open="(open: boolean) => open && emit('menu')">
          <DropdownMenuTrigger as-child>
            <PButton variant="ghost" :disabled="!shown || exporting">
              <template #icon><PIcon name="external" :size="12" /></template>
              Export {{ shown }}
            </PButton>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" class="w-56">
            <DropdownMenuItem v-for="item in FORMATS" :key="item.format" @select="emit('export', item.format, false)">{{ item.label }}, secrets masked</DropdownMenuItem>
            <template v-if="canReveal">
              <DropdownMenuItem v-for="item in FORMATS" :key="`r-${item.format}`" @select="emit('export', item.format, true)">{{ item.label }} as recorded</DropdownMenuItem>
            </template>
          </DropdownMenuContent>
        </DropdownMenu>
        <PButton variant="primary" :disabled="!canRecord" @click="emit('record')">
          <template #icon><PIcon name="plus" :size="12" /></template>
          Record finding
        </PButton>
      </div>
    </div>

    <div class="p-findings-head__pulse">
      <div class="p-findings-head__figure">
        <span>Total</span>
        <b>{{ all.length }}</b>
        <span v-if="mix.length" class="p-findings-head__mix">
          <i v-for="part in mix" :key="part.sev" :style="{ flexGrow: part.count, background: `var(--sev-${part.sev})` }" />
        </span>
      </div>
      <div class="p-findings-head__figure"><span>Open</span><b>{{ totals.open }}</b></div>
      <div class="p-findings-head__figure"><span>Validated</span><b>{{ totals.validated }}</b></div>
      <div class="p-findings-head__figure"><span>Reported</span><b>{{ totals.reported }}</b></div>

      <label class="p-findings-head__search">
        <PIcon name="search" :size="13" />
        <input v-model="query" type="search" placeholder="Search title, URL, CWE, signature" aria-label="Search findings" />
      </label>
    </div>
  </header>
</template>

<style scoped>
.p-findings-head {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.p-findings-head__top {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.p-findings-head__eyebrow {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-findings-head h1 {
  margin: 4px 0 0;
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.1;
}

.p-findings-head__actions {
  display: flex;
  gap: 8px;
}

.p-findings-head__pulse {
  display: flex;
  align-items: flex-end;
  gap: 8px 36px;
  flex-wrap: wrap;
}

.p-findings-head__figure {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 64px;
}

.p-findings-head__figure span:first-child {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-findings-head__figure b {
  font-family: var(--font-display);
  font-size: 26px;
  font-weight: 600;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}

.p-findings-head__mix {
  display: flex;
  gap: 2px;
  width: 120px;
  height: 4px;
  margin-top: 4px;
  border-radius: 999px;
  overflow: hidden;
}

.p-findings-head__mix i {
  min-width: 4px;
}

.p-findings-head__search {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 300px;
  height: 34px;
  margin-left: auto;
  padding: 0 12px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-faint);
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-findings-head__search:focus-within {
  box-shadow:
    inset 0 0 0 1px var(--focus),
    0 0 0 3px var(--accent-soft);
}

.p-findings-head__search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-size: 12.5px;
  color: var(--fg);
}

.p-findings-head__search input::placeholder {
  color: var(--fg-faint);
}

@media (max-width: 639.98px) {
  .p-findings-head__search {
    width: 100%;
  }

  .p-findings-head__pulse {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
    width: 100%;
  }

  .p-findings-head__figure {
    min-width: 0;
  }

  .p-findings-head__pulse > .p-findings-head__search {
    grid-column: 1 / -1;
  }
}
</style>

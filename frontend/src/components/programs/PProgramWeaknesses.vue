<script setup lang="ts">
/**
 * What a program says about kinds of reports: the report categories it
 * excludes from rewards (shown first, they change what is worth
 * reporting), the weakness types it lists with their CWE, and, on
 * request, its disclosed reports on Hacktivity (read now, not stored;
 * only disclosed ones).
 */

import { ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import { bountyApi } from '@/api/resources'
import type { BountyProgramDetail, DisclosedReport } from '@/api/bountyTypes'
import { useUiStore } from '@/stores/ui'

const props = defineProps<{ program: BountyProgramDetail }>()

const ui = useUiStore()

const disclosed = ref<DisclosedReport[] | null>(null)
const loading = ref<boolean>(false)

async function loadDisclosed(): Promise<void> {
  loading.value = true

  try {
    disclosed.value = await bountyApi.hacktivity(props.program.id)
  } catch (error) {
    ui.fail(error)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section v-if="program.exclusions?.length || program.weaknesses?.length || program.provider === 'hackerone'" class="p-pweak" aria-label="Weaknesses and exclusions">
    <div v-if="program.exclusions?.length">
      <h3>Excluded from rewards</h3>
      <ul class="p-pweak__list">
        <li v-for="item in program.exclusions" :key="item.category"><strong>{{ item.category }}</strong><span v-if="item.details">{{ item.details }}</span></li>
      </ul>
    </div>

    <div v-if="program.weaknesses?.length">
      <h3>Weakness types ({{ program.weaknesses.length }})</h3>
      <p class="p-pweak__chips">
        <span v-for="item in program.weaknesses" :key="item.name" class="p-pweak__chip">{{ item.name }}<abbr v-if="item.cwe">{{ item.cwe }}</abbr></span>
      </p>
    </div>

    <div v-if="program.provider === 'hackerone'">
      <h3>Disclosed reports</h3>
      <PButton v-if="disclosed === null" variant="ghost" size="sm" :disabled="loading" @click="loadDisclosed">{{ loading ? 'Reading Hacktivity…' : 'Read from Hacktivity' }}</PButton>
      <p v-else-if="!disclosed.length" class="p-pweak__empty">No disclosed reports.</p>
      <ul v-else class="p-pweak__list">
        <li v-for="item in disclosed" :key="item.url ?? item.title ?? ''">
          <a :href="item.url ?? undefined" target="_blank" rel="noopener noreferrer"><strong>{{ item.title }}</strong></a>
          <span>{{ [item.severity, item.cwe, item.awarded ? `$${item.awarded.toLocaleString()} awarded` : null, item.disclosed_at ? new Date(item.disclosed_at).toLocaleDateString() : null].filter(Boolean).join(' · ') }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>

<style scoped>
.p-pweak {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.p-pweak h3 {
  margin: 0 0 8px;
  font-size: 13px;
  font-weight: 600;
}

.p-pweak__list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 12.5px;
}

.p-pweak__list li {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-pweak__list strong {
  font-weight: 500;
  color: var(--fg);
}

.p-pweak__list span {
  color: var(--fg-muted);
}

.p-pweak__list a {
  color: inherit;
  text-decoration: none;
}

.p-pweak__list a:hover strong {
  text-decoration: underline;
}

.p-pweak__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
}

.p-pweak__chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--surface-2);
  font-size: 12px;
  color: var(--fg-muted);
}

.p-pweak__chip abbr {
  font-family: var(--font-mono);
  font-size: 10.5px;
  text-decoration: none;
  color: var(--fg-faint);
}

.p-pweak__empty {
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-faint);
}
</style>

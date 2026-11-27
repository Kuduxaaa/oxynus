<script setup lang="ts">
/**
 * How to fix a finding: the remediation text and links derived from its
 * CWE and CVE identifiers.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Finding } from '@/types'
import { findingReferences } from '@/utils/findingView'

interface Props {
  finding: Finding
}

const props = defineProps<Props>()

const references = computed(() => findingReferences(props.finding))
</script>

<template>
  <div class="p-finding-fix">
    <section>
      <h3>Suggested fix</h3>
      <p v-if="finding.remediation" class="p-finding-fix__prose">{{ finding.remediation }}</p>
      <p v-else class="p-finding-fix__muted">No remediation recorded.</p>
    </section>

    <section v-if="references.length">
      <h3>References</h3>
      <a v-for="reference in references" :key="reference.href" :href="reference.href" target="_blank" rel="noopener noreferrer" class="p-finding-fix__ref">
        <PIcon name="external" :size="11" />
        <span>{{ reference.label }}</span>
        <span class="p-finding-fix__url">{{ reference.href.replace(/^https:\/\//, '') }}</span>
      </a>
    </section>
  </div>
</template>

<style scoped>
.p-finding-fix {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.p-finding-fix h3 {
  margin: 0 0 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-finding-fix__prose {
  margin: 0;
  font-size: 13px;
  line-height: 1.65;
  color: var(--fg-muted);
  white-space: pre-wrap;
}

.p-finding-fix__muted {
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-finding-fix__ref {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  margin: 0 -8px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg);
  transition: background-color var(--dur-fast) var(--ease);
}

.p-finding-fix__ref:hover {
  background: var(--hover);
}

.p-finding-fix__url {
  min-width: 0;
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 400;
  color: var(--fg-faint);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>

<script setup lang="ts">
/**
 * One cell of the HTTP history table: the value of `column` for `entry`,
 * formatted for that column (method chip, lock on HTTPS hosts, masked
 * path, coloured status, sizes and times aligned as numbers).
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { ProxyEntry } from '@/types'
import { clock, shortMime } from '@/utils/flowColumns'
import { formatBytes } from '@/utils/format'
import { maskUrl } from '@/utils/secrets'

interface Props {
  column: string
  entry:  ProxyEntry
}

defineProps<Props>()

function statusClass(entry: ProxyEntry): string {
  if (entry.error) {
    return 'tok-status-5'
  }

  return entry.status ? `tok-status tok-status-${String(entry.status)[0]}` : 'p-flows__faint'
}
</script>

<template>
  <span v-if="column === 'id'" class="p-flows__td p-flows__mono p-flows__faint">{{ entry.id }}</span>
  <span v-else-if="column === 'method'" class="p-flows__td">
    <span class="p-flows__method" :class="`tok-method-${entry.method.toLowerCase()}`">{{ entry.method }}</span>
  </span>
  <span v-else-if="column === 'host'" class="p-flows__td p-flows__host">
    <PIcon v-if="entry.is_https" name="lock" :size="10" class="p-flows__lock" />
    {{ entry.host }}
  </span>
  <span v-else-if="column === 'path'" class="p-flows__td p-flows__mono">{{ maskUrl(entry.path) }}</span>
  <span v-else-if="column === 'status'" class="p-flows__td p-flows__mono" :class="statusClass(entry)">
    {{ entry.error ? 'ERR' : entry.status || '—' }}
  </span>
  <span v-else-if="column === 'mime'" class="p-flows__td p-flows__faint">{{ shortMime(entry.mime) }}</span>
  <span v-else-if="column === 'size'" class="p-flows__td p-flows__num">{{ formatBytes(entry.size) }}</span>
  <span v-else-if="column === 'duration'" class="p-flows__td p-flows__num">{{ entry.dur }} ms</span>
  <span v-else-if="column === 'source'" class="p-flows__td p-flows__faint">{{ entry.source }}</span>
  <span v-else class="p-flows__td p-flows__num p-flows__faint">{{ clock(entry.ts) }}</span>
</template>

<style scoped>
.p-flows__td {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  padding: 0 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.p-flows__mono {
  font-family: var(--font-mono);
  font-size: 12px;
  display: block;
  line-height: 32px;
}

.p-flows__num {
  justify-content: flex-end;
  font-variant-numeric: tabular-nums;
  color: var(--fg-muted);
}

.p-flows__faint {
  color: var(--fg-faint);
}

.p-flows__host {
  color: var(--fg-muted);
}

.p-flows__lock {
  flex-shrink: 0;
  color: var(--fg-faint);
}

.p-flows__method {
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 7px;
  border-radius: 6px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.02em;
  color: var(--m-other);
  background: rgba(255, 255, 255, 0.05);
}

.p-flows__method.tok-method-get {
  color: var(--m-get);
  background: rgba(134, 199, 154, 0.1);
}

.p-flows__method.tok-method-post {
  color: var(--m-post);
  background: rgba(228, 169, 87, 0.1);
}

.p-flows__method.tok-method-put,
.p-flows__method.tok-method-patch {
  color: var(--m-put);
  background: rgba(180, 165, 230, 0.1);
}

.p-flows__method.tok-method-delete {
  color: var(--m-delete);
  background: rgba(240, 122, 102, 0.1);
}
</style>

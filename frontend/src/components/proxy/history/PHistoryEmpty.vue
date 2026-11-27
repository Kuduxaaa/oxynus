<script setup lang="ts">
/**
 * What the HTTP history shows before any traffic is loaded: skeleton rows
 * while the first page loads, otherwise how to point a browser at the
 * proxy (and to start capture first when this vault is not capturing).
 */

import { computed } from 'vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import { useProxyStore } from '@/stores/proxy'

const proxy = useProxyStore()

const setupHint = computed<string>(() => {
  const status = proxy.status
  const address = status ? `${status.host}:${status.port}` : 'the proxy address'
  const start = proxy.capturingHere ? '' : 'Start capture for this vault, then s'

  return `${start || 'S'}et your browser's HTTP and HTTPS proxy to ${address}. To read HTTPS, install the proxy CA certificate from Proxy settings.`
})
</script>

<template>
  <div class="p-history__empty">
    <div v-if="proxy.loading" class="p-history__loading">
      <div v-for="line in 10" :key="line" class="p-history__bone-row">
        <span class="phantom-skeleton" style="width: 48px" />
        <span class="phantom-skeleton" style="width: 56px" />
        <span class="phantom-skeleton" :style="{ width: `${140 + ((line * 37) % 90)}px` }" />
        <span class="phantom-skeleton" :style="{ width: `${220 + ((line * 53) % 200)}px` }" />
      </div>
    </div>

    <PEmptyTorii v-else title="No traffic yet" :hint="setupHint" />
  </div>
</template>

<style scoped>
.p-history__empty {
  flex: 1;
  display: flex;
  min-height: 0;
}

.p-history__empty > :only-child {
  flex: 1;
}

.p-history__loading {
  display: grid;
  align-content: start;
  gap: 14px;
  padding: 18px 24px;
}

.p-history__bone-row {
  display: flex;
  gap: 18px;
}

.p-history__bone-row span {
  height: 12px;
  border-radius: 4px;
}
</style>

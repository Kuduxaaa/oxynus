<script setup lang="ts">
/**
 * CA certificate card: download link for the public certificate of the
 * interception authority and how to trust it. The private key never
 * leaves the backend.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import PSettingsCard from './PSettingsCard.vue'
import { useProxyStore } from '@/stores/proxy'

const TEXT = [
  'Phantom signs certificates for the sites you visit with its own authority. Trust it in',
  'your browser or system store to inspect HTTPS. Only the public certificate is',
  'exported; the private key stays on the backend.',
].join(' ')

const proxy = useProxyStore()
</script>

<template>
  <PSettingsCard icon="lock" title="CA certificate" :text="TEXT">
    <div class="p-settings-ca">
      <a v-if="proxy.status?.ca_cert_url" class="p-settings-ca__download" :href="proxy.status.ca_cert_url" download>
        <PIcon name="lock" :size="14" />
        Download phantom-ca.pem
      </a>

      <span class="p-settings-ca__hint">Firefox: Settings → Certificates → Import. Chrome / system: open the file and trust it for websites.</span>
    </div>
  </PSettingsCard>
</template>

<style scoped>
.p-settings-ca {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.p-settings-ca__download {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 36px;
  padding: 0 16px;
  border-radius: var(--r-3);
  background: var(--fg);
  font-size: 13px;
  font-weight: 600;
  color: var(--bg);
  transition:
    transform var(--dur-fast) var(--ease-out),
    opacity var(--dur-fast) var(--ease);
}

.p-settings-ca__download:hover {
  opacity: 0.9;
}

.p-settings-ca__download:active {
  transform: scale(0.97);
}

.p-settings-ca__hint {
  flex: 1;
  min-width: 220px;
  margin: 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-faint);
}
</style>

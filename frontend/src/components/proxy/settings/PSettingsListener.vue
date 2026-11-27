<script setup lang="ts">
/**
 * Listener card: the interface and port the proxy accepts connections on,
 * bound with `v-model:host` and `v-model:port`.
 *
 * Shows a retry on a load failure and a skeleton while loading. Choosing a
 * non-loopback interface raises a warning; a deployment with a fixed bind
 * address (Docker) renders the controls read-only with a note.
 */

import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSettingsCard from './PSettingsCard.vue'
import PSettingsInterfaces from './PSettingsInterfaces.vue'
import PSettingsPort from './PSettingsPort.vue'
import type { ProxySettings } from '@/api/types'

interface Props {
  settings:  ProxySettings | null
  loadError: string | null
  portError: string | null
  exposed:   boolean
}

defineProps<Props>()

const emit = defineEmits<{ retry: [] }>()

const host = defineModel<string>('host', { required: true })
const port = defineModel<number>('port', { required: true })
</script>

<template>
  <PSettingsCard icon="proxy" title="Listener" text="Where the proxy accepts connections. Loopback keeps it private to this machine.">
    <div v-if="loadError" class="p-settings-listener__error">
      {{ loadError }}
      <PButton size="sm" variant="ghost" @click="emit('retry')">Try again</PButton>
    </div>

    <div v-else-if="!settings" class="p-settings-listener__skeleton" role="status" aria-busy="true" aria-label="Loading">
      <div v-for="line in 3" :key="line" class="phantom-skeleton" aria-hidden="true" />
    </div>

    <template v-else>
      <div class="p-settings-listener__label">Interface</div>

      <PSettingsInterfaces v-model="host" :interfaces="settings.interfaces" :disabled="!settings.configurable" />

      <div class="p-settings-listener__label">Port</div>

      <PSettingsPort v-model="port" :disabled="!settings.configurable" />

      <p v-if="portError" class="p-settings-listener__error">{{ portError }}</p>

      <Transition name="p-settings-listener__fade">
        <p v-if="exposed" class="p-settings-listener__warn">
          <PIcon name="lock" :size="14" />
          Devices on this network will be able to route traffic through Phantom and read
          decrypted HTTPS. Use this only on networks you trust.
        </p>
      </Transition>

      <p v-if="!settings.configurable" class="p-settings-listener__note">
        This deployment fixes the listening address (for example inside Docker). Change it in
        the deployment configuration.
      </p>
    </template>
  </PSettingsCard>
</template>

<style scoped>
.p-settings-listener__label {
  margin-bottom: -8px;
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-muted);
}

.p-settings-listener__warn {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  margin: 0;
  padding: 12px 14px;
  border-radius: var(--r-3);
  background: var(--sev-medium-bg);
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--warn);
}

.p-settings-listener__note {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-faint);
}

.p-settings-listener__error {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-size: 12.5px;
  color: var(--err);
}

.p-settings-listener__skeleton {
  display: grid;
  gap: 10px;
}

.p-settings-listener__skeleton > * {
  height: 44px;
  border-radius: var(--r-3);
}

.p-settings-listener__fade-enter-active,
.p-settings-listener__fade-leave-active {
  transition: opacity var(--dur) var(--ease);
}

.p-settings-listener__fade-enter-from,
.p-settings-listener__fade-leave-to {
  opacity: 0;
}
</style>

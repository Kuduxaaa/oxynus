<script setup lang="ts">
/**
 * Proxy settings: getting a browser connected, where the proxy listens,
 * the interception CA certificate, and how upstream certificates are
 * verified.
 *
 * The listening interface and port are saved on the backend, which
 * restarts a running listener on the new address (and keeps the old one if
 * the new address cannot be bound). Unsaved changes raise a save bar from
 * the bottom. In a Docker deployment the bind address is fixed by the
 * container and the listener card is read-only. Only the CA's public
 * certificate is exported; the private key never leaves the backend.
 */

import PSettingsCa from './PSettingsCa.vue'
import PSettingsConnect from './PSettingsConnect.vue'
import PSettingsListener from './PSettingsListener.vue'
import PSettingsSaveBar from './PSettingsSaveBar.vue'
import PSettingsUpstreamTls from './PSettingsUpstreamTls.vue'
import { useProxySettingsForm } from '@/composables/useProxySettingsForm'

const { settings, loadError, host, port, saving, portError, dirty, exposedChoice, load, save, discard } = useProxySettingsForm()
</script>

<template>
  <div class="p-settings">
    <div class="p-settings__column">
      <PSettingsConnect />

      <PSettingsListener
        v-model:host="host"
        v-model:port="port"
        :settings="settings"
        :load-error="loadError"
        :port-error="portError"
        :exposed="exposedChoice"
        @retry="load"
      />

      <PSettingsCa />

      <PSettingsUpstreamTls />
    </div>

    <PSettingsSaveBar
      :visible="dirty"
      :host="host"
      :port="port"
      :invalid="Boolean(portError)"
      :saving="saving"
      @save="save"
      @discard="discard"
    />
  </div>
</template>

<style scoped>
.p-settings {
  position: relative;
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.p-settings__column {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 760px;
  margin: 0 auto;
  padding: 28px 28px 120px;
}
</style>

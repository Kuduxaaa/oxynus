<script setup lang="ts">
/**
 * The Connect an agent step, built from the pieces of Settings → AI &
 * Agents: the MCP server switch, the client choice (Claude Code over the
 * live channel, Codex, another MCP client, a custom Bridge client), the
 * token form (name, permissions, expiry) and, once created, the token
 * shown once with that client's steps (for Claude Code the live channel
 * commands of this machine, with the Windows or WSL choice when the
 * backend runs in WSL). The footer creates the token or skips the step.
 */

import { computed, onMounted } from 'vue'
import { bridgeClients } from '@/composables/useBridgeFlow'
import type { WelcomeFlow } from '@/composables/useWelcomeFlow'
import { t } from '@/i18n'
import { useConnectionsStore } from '@/stores/connections'
import PAiBridgeClients from '@/components/settings/ai/PAiBridgeClients.vue'
import PAiBridgeForm from '@/components/settings/ai/PAiBridgeForm.vue'
import PConnMcpSwitch from '@/components/settings/connections/PConnMcpSwitch.vue'
import PConnTokenResult from '@/components/settings/connections/PConnTokenResult.vue'
import '@/components/organisms/composer-content.css'
import '@/components/settings/connections/connections.css'

interface Props {
  flow: WelcomeFlow
}

const props = defineProps<Props>()

const connections = useConnectionsStore()

const bridge = computed(() => props.flow.bridge)
const placeholder = computed<string | undefined>(() => bridgeClients().find((item) => item.key === bridge.value.client.value)?.placeholder)

onMounted(() => {
  if (!connections.model && !connections.loading) {
    void connections.load()
  }
})
</script>

<template>
  <div class="p-welcome-agent">
    <PConnMcpSwitch />

    <p class="p-welcome-agent__later">{{ t('welcome.agent.later') }}</p>

    <template v-if="flow.agent.value">
      <p class="p-welcome-agent__issued" role="status">{{ t('welcome.agent.issued') }}</p>
      <PConnTokenResult :issued="flow.agent.value.issued" :rotated="false" :client="flow.agent.value.client" />
    </template>

    <p v-else-if="connections.error && !connections.model" class="p-conn-error" role="alert">
      {{ t('welcome.agent.loadFailed', { error: connections.error }) }}
    </p>

    <p v-else-if="!connections.model" class="p-welcome-agent__later">{{ t('welcome.agent.loading') }}</p>

    <PAiBridgeClients v-else-if="!bridge.client.value" @pick="bridge.choose" />

    <template v-else>
      <PAiBridgeForm :form="bridge.form" :model="connections.model" :placeholder="placeholder" />
      <p v-if="bridge.error.value" class="p-conn-error" role="alert">{{ bridge.error.value }}</p>
    </template>
  </div>
</template>

<style scoped>
.p-welcome-agent {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.p-welcome-agent__later {
  margin: -6px 0 0;
  font-size: var(--t-sm);
  line-height: 1.55;
  color: var(--fg-subtle);
}

.p-welcome-agent__issued {
  margin: 0;
  font-size: var(--t-base);
  line-height: 1.55;
  color: var(--fg-muted);
}
</style>

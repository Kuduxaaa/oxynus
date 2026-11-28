<script setup lang="ts">
/**
 * The first step of a new provider: which one. Cloud providers and
 * OpenAI-compatible endpoints are remote (https only); Ollama and LM
 * Studio run on this machine and are local, reached only at the host
 * and port you confirm next.
 */

import { computed } from 'vue'
import type { ProviderPreset } from '@/api/providerTypes'
import { t } from '@/i18n'
import { providerHint } from '@/utils/connections/providers'
import '../connections.css'
import './providers.css'

interface Props {
  presets: ProviderPreset[]
}

const props = defineProps<Props>()

const emit = defineEmits<{ pick: [preset: ProviderPreset] }>()

const groups = computed(() => [
  { key: 'remote', title: t('connections.providers.presets.cloud'), items: props.presets.filter((item) => item.mode === 'remote') },
  { key: 'local',  title: t('connections.providers.presets.local'), items: props.presets.filter((item) => item.mode === 'local') },
])
</script>

<template>
  <section v-for="group in groups" :key="group.key" class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">{{ group.title }}</h3>
    </header>

    <div class="p-prov-presets">
      <button v-for="item in group.items" :key="item.kind" type="button" class="p-prov-preset" @click="emit('pick', item)">
        <span class="p-prov-preset__mark" aria-hidden="true">{{ item.label.slice(0, 1) }}</span>
        <span class="p-prov-preset__text">
          <strong>{{ item.label }}</strong>
          <span>{{ providerHint(item) }}</span>
          <code>{{ item.base_url === 'https://' ? t('connections.providers.presets.yourEndpoint') : item.base_url }}</code>
        </span>
        <span class="p-prov-badge" :class="`is-${item.mode}`">{{ t(`connections.providers.modes.${item.mode}`) }}</span>
      </button>
    </div>
  </section>
</template>

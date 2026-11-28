<script setup lang="ts">
/**
 * The first step of a new provider: which one. Cloud providers and
 * OpenAI-compatible endpoints are remote (https only); Ollama and LM
 * Studio run on this machine and are local, reached only at the host
 * and port you confirm next.
 */

import { computed } from 'vue'
import type { ProviderPreset } from '@/api/providerTypes'
import '../connections.css'
import './providers.css'

interface Props {
  presets: ProviderPreset[]
}

const props = defineProps<Props>()

const emit = defineEmits<{ pick: [preset: ProviderPreset] }>()

const groups = computed(() => [
  { title: 'Cloud', items: props.presets.filter((item) => item.mode === 'remote') },
  { title: 'On this machine or network', items: props.presets.filter((item) => item.mode === 'local') },
])
</script>

<template>
  <section v-for="group in groups" :key="group.title" class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">{{ group.title }}</h3>
    </header>

    <div class="p-prov-presets">
      <button v-for="item in group.items" :key="item.kind" type="button" class="p-prov-preset" @click="emit('pick', item)">
        <span class="p-prov-preset__mark" aria-hidden="true">{{ item.label.slice(0, 1) }}</span>
        <span class="p-prov-preset__text">
          <strong>{{ item.label }}</strong>
          <span>{{ item.hint }}</span>
          <code>{{ item.base_url === 'https://' ? 'your endpoint' : item.base_url }}</code>
        </span>
        <span class="p-prov-badge" :class="`is-${item.mode}`">{{ item.mode }}</span>
      </button>
    </div>
  </section>
</template>

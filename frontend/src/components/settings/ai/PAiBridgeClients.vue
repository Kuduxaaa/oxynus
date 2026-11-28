<script setup lang="ts">
/**
 * Bridge, step one: which agent connects. Each choice fills the next
 * step with a fitting name and permission preset.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { BridgeClient } from '@/composables/useAiComposer'
import { bridgeClients } from '@/composables/useBridgeFlow'
import { t } from '@/i18n'
import './ai.css'

const emit = defineEmits<{ pick: [client: BridgeClient] }>()
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">{{ t('ai.clients.title') }}</h3>
      <p class="p-composer-section__hint">{{ t('ai.clients.hint') }}</p>
    </header>

    <div class="p-ai-choices">
      <button v-for="(item, index) in bridgeClients()" :key="item.key" type="button" class="p-ai-choice" :autofocus="index === 0" @click="emit('pick', item.key)">
        <span class="p-ai-choice__text">
          <strong>{{ item.title }}</strong>
          <span>{{ item.line }}</span>
        </span>
        <PIcon name="chevron-right" :size="14" />
      </button>
    </div>
  </section>
</template>

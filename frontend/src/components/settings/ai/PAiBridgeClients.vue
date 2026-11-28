<script setup lang="ts">
/**
 * Bridge, step one: which agent connects. Each choice fills the next
 * step with a fitting name and permission preset; Claude Code over the
 * live channel is the recommended one.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { BridgeClient } from '@/composables/useAiComposer'
import { CLIENTS } from '@/composables/useBridgeFlow'
import './ai.css'

const emit = defineEmits<{ pick: [client: BridgeClient] }>()
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Which agent connects?</h3>
      <p class="p-composer-section__hint">Every Bridge connection gets its own token, works across all vaults and does only what its permissions allow.</p>
    </header>

    <div class="p-ai-choices">
      <button v-for="(item, index) in CLIENTS" :key="item.key" type="button" class="p-ai-choice" :autofocus="index === 0" @click="emit('pick', item.key)">
        <span class="p-ai-choice__text">
          <strong>{{ item.title }} <em v-if="item.recommended">Recommended</em></strong>
          <span>{{ item.line }}</span>
        </span>
        <PIcon name="chevron-right" :size="14" />
      </button>
    </div>
  </section>
</template>

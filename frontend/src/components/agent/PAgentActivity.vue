<script setup lang="ts">
/**
 * Tool activity of an agent (a tool call, its result, progress, an
 * attachment, a decision) as one collapsed line that opens to the full
 * text, masked like everything shown in Phantom.
 */

import { computed, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { Message } from '@/api/bridgeTypes'
import { activityLine } from '@/utils/agent/activity'
import { maskText } from '@/utils/secrets'
import PAgentRefChip from './PAgentRefChip.vue'
import './agent-work.css'
import './agent-thread.css'

interface Props {
  message: Message
  text:    string
}

const props = defineProps<Props>()

const open = ref<boolean>(false)

const line = computed(() => activityLine({ ...props.message, content: props.text }))
const time = computed<string>(() => (props.message.created_at ? new Date(props.message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : ''))
</script>

<template>
  <div class="p-turn p-act" :class="{ 'is-open': open }">
    <button type="button" class="p-act__line" :aria-expanded="line.more ? open : undefined" :disabled="!line.more && !message.refs.length" @click="open = !open">
      <PIcon class="p-act__chev" name="arrow-right" :size="11" />
      <span class="p-act__label">{{ line.label }}</span>
      <span class="p-act__text">{{ maskText(line.text) || '…' }}</span>
      <span class="p-act__time">{{ time }}</span>
    </button>

    <template v-if="open">
      <pre v-if="line.more" class="p-act__detail">{{ maskText(text) }}</pre>
      <div v-if="message.refs.length" class="p-turn__refs">
        <PAgentRefChip v-for="item in message.refs" :key="`${item.kind}:${item.id}`" :item="item" />
      </div>
    </template>
  </div>
</template>

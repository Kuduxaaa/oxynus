<script setup lang="ts">
/**
 * One written message: the user's words as a quiet surface with a subtle
 * delivery note (queued, failed with Retry), an agent's reply as
 * Markdown through the notes' safe renderer (highlighted code with
 * Copy, reference chips that open their module), streaming with a thin
 * vermillion caret, and errors with what went wrong.
 */

import { computed } from 'vue'
import PNoteMarkdown from '@/components/notes/PNoteMarkdown.vue'
import type { NoteLink } from '@/api/notesTypes'
import type { BridgeRef, Message } from '@/api/bridgeTypes'
import { deliveryLabel, messageShape } from '@/utils/agent/activity'
import { parseMarkdown } from '@/utils/notes/markdown'
import { maskText } from '@/utils/secrets'
import PAgentMonogram from './PAgentMonogram.vue'
import PAgentRefChip from './PAgentRefChip.vue'
import './agent-thread.css'

interface Props {
  message:   Message
  text:      string
  gap?:      boolean
  agentName: string
  online:    boolean
}

const props = withDefaults(defineProps<Props>(), {
  gap: false,
})

const emit = defineEmits<{ retry: [] }>()

const LINKS = new Map<string, NoteLink>()

const shape = computed(() => messageShape(props.message))
const blocks = computed(() => parseMarkdown(props.text))
const refs = computed<BridgeRef[]>(() => props.message.refs ?? [])
const note = computed<string | null>(() => deliveryLabel(props.message.delivery, props.online, props.message.failed_reason))

const time = computed<string>(() => {
  const at = props.message.created_at ? new Date(props.message.created_at) : null

  return at ? at.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''
})
</script>

<template>
  <article v-if="shape === 'user'" class="p-turn p-turn--user" :aria-label="`You, ${time}`">
    <div class="p-turn__body">{{ maskText(message.content) }}</div>

    <div v-if="refs.length" class="p-turn__refs">
      <PAgentRefChip v-for="item in refs" :key="`${item.kind}:${item.id}`" :item="item" />
    </div>

    <p v-if="note" class="p-turn__meta" :class="{ 'is-failed': message.delivery === 'failed' }">
      <span>{{ note }}</span>
      <button v-if="message.delivery === 'failed'" type="button" class="p-turn__link" @click="emit('retry')">Retry</button>
    </p>
  </article>

  <article v-else-if="shape === 'error'" class="p-turn p-turn--error" role="alert">
    <header class="p-turn__head">
      <PAgentMonogram :name="agentName" :size="18" />
      <strong>{{ agentName }}</strong>
      <span class="p-turn__time">{{ time }}</span>
    </header>
    <div class="p-turn__body">{{ maskText(message.content) || 'The agent reported an error.' }}</div>
  </article>

  <p v-else-if="shape === 'system'" class="p-turn p-turn--system">{{ maskText(message.content) }}</p>

  <article v-else class="p-turn p-turn--agent" :aria-busy="message.streaming">
    <header class="p-turn__head">
      <PAgentMonogram :name="agentName" :size="18" />
      <strong>{{ agentName }}</strong>
      <span class="p-turn__time">{{ time }}</span>
    </header>

    <div class="p-turn__md" :class="{ 'is-streaming': message.streaming && text }">
      <PNoteMarkdown v-if="text.trim()" :blocks="blocks" :reveal="false" :links="LINKS" readonly />
      <span v-else-if="message.streaming" class="p-turn__caret" aria-label="Writing" />
    </div>

    <p v-if="gap" class="p-turn__gap">Part of this reply was missed; the full text appears when it completes.</p>

    <div v-if="refs.length" class="p-turn__refs">
      <PAgentRefChip v-for="item in refs" :key="`${item.kind}:${item.id}`" :item="item" />
    </div>
  </article>
</template>

<script setup lang="ts">
/**
 * The two kinds of AI connection, as two choices: Standard AI (a model
 * Phantom calls) and Bridge (an external agent that connects to
 * Phantom). Shown on the overview to explain the module, and as the
 * first step of Add connection. The arrow keys move between the cards;
 * Enter or a click picks one.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import type { IconName } from '@/components/icons/icon-paths'
import './ai.css'

interface Props {
  heading?: string
}

withDefaults(defineProps<Props>(), { heading: 'Two ways to bring AI into Phantom' })

const emit = defineEmits<{ add: [kind: 'standard' | 'bridge'] }>()

const KINDS: { key: 'standard' | 'bridge'; icon: IconName; title: string; line: string; examples: string; action: string }[] = [
  {
    key:      'standard',
    icon:     'cpu',
    title:    'Standard AI',
    line:     'Phantom talks to a model. You chat on the Agent page; the model works with Phantom\'s tools under the permissions you set.',
    examples: 'OpenAI · Anthropic · DeepSeek · Gemini · OpenAI-compatible · Ollama · LM Studio',
    action:   'Add a model',
  },
  {
    key:      'bridge',
    icon:     'plug',
    title:    'Bridge',
    line:     'An agent you already run connects to Phantom with a token and uses its tools from its own session.',
    examples: 'Claude Code (live channel) · Codex · any MCP client',
    action:   'Connect an agent',
  },
]

/**
 * Move focus to the other card with the arrow keys.
 */
function move(event: KeyboardEvent): void {
  const cards = [...((event.currentTarget as HTMLElement).querySelectorAll<HTMLElement>('button'))]
  const index = cards.indexOf(document.activeElement as HTMLElement)

  cards[(index + 1) % cards.length]?.focus()
}
</script>

<template>
  <section class="p-ai-kinds" aria-labelledby="p-ai-kinds">
    <h2 id="p-ai-kinds" class="p-ai-label">{{ heading }}</h2>

    <div class="p-ai-kinds__grid" @keydown.right.prevent="move" @keydown.left.prevent="move" @keydown.down.prevent="move" @keydown.up.prevent="move">
      <button v-for="kind in KINDS" :key="kind.key" type="button" class="p-ai-kind" :data-kind="kind.key" @click="emit('add', kind.key)">
        <span class="p-ai-kind__icon" aria-hidden="true"><PIcon :name="kind.icon" :size="18" /></span>

        <span class="p-ai-kind__text">
          <strong>{{ kind.title }}</strong>
          <span>{{ kind.line }}</span>
          <small>{{ kind.examples }}</small>
        </span>

        <span class="p-ai-kind__go">{{ kind.action }} <PIcon name="arrow-right" :size="13" /></span>
      </button>
    </div>
  </section>
</template>

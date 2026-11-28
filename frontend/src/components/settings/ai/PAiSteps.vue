<script setup lang="ts">
/**
 * A list of next steps: a badge (the step number while it is open, a
 * check once done, a vermillion dot for what needs the user now), the
 * title with a one-line description, and the action as a quiet button on
 * the right. Only an open step's action is emphasised.
 */

import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { t } from '@/i18n'
import type { NextStep } from '@/utils/connections/nextSteps'
import './ai.css'

interface Props {
  steps:    NextStep[]
  urgent?:  boolean
  busyKey?: string | null
}

withDefaults(defineProps<Props>(), { urgent: false, busyKey: null })

const emit = defineEmits<{ run: [step: NextStep] }>()
</script>

<template>
  <ol class="p-ai-steps__list">
    <li v-for="(step, index) in steps" :key="step.key" class="p-ai-step" :class="{ 'is-done': step.done, 'is-urgent': urgent }">
      <span class="p-ai-step__mark" aria-hidden="true">
        <PIcon v-if="step.done" name="check" :size="12" />
        <i v-else-if="urgent" />
        <template v-else>{{ index + 1 }}</template>
      </span>

      <div class="p-ai-step__text">
        <strong>{{ step.title }}<span class="p-ai-visually-hidden">{{ step.done ? t('ai.steps.done') : urgent ? t('ai.steps.needsYou') : t('ai.steps.todo') }}</span></strong>
        <span :title="step.text">{{ step.text }}</span>
      </div>

      <PButton :variant="step.done ? 'ghost' : 'secondary'" size="sm" :disabled="busyKey === step.key" @click="emit('run', step)">{{ step.label }}</PButton>
    </li>
  </ol>
</template>

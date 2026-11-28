<script setup lang="ts">
/**
 * One tool step: icon by kind, the tool in words, a short target, the
 * duration and a status dot on one line; opening it shows the arguments
 * and the (masked) result in small mono blocks with Copy, each bounded
 * with its own scroll.
 */

import { computed, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { duration, pretty, type ToolStep } from '@/utils/agent/tools'
import { maskText } from '@/utils/secrets'
import { useUiStore } from '@/stores/ui'
import PAgentRefChip from './PAgentRefChip.vue'

interface Props {
  step: ToolStep
}

const props = defineProps<Props>()

const ui = useUiStore()

const open = ref<boolean>(false)

const args = computed<string>(() => maskText(props.step.args))
const result = computed<string>(() => (props.step.result === null ? '' : maskText(pretty(props.step.result))))
const more = computed<boolean>(() => Boolean(args.value || result.value || props.step.refs.length))
const took = computed<string>(() => duration(props.step.durationMs))

const STATUS: Record<ToolStep['status'], string> = {
  running: 'Running',
  ok:      'Done',
  failed:  'Failed',
  denied:  'Denied',
  idle:    'No result',
}

async function copy(text: string, what: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text)
    ui.notify(`${what} copied`)
  } catch (error) {
    ui.fail(error)
  }
}
</script>

<template>
  <div class="p-step" :class="[`is-${step.status}`, { 'is-open': open }]">
    <button
      type="button"
      class="p-step__line"
      :aria-expanded="more ? open : undefined"
      :disabled="!more"
      :title="step.name"
      @click="open = !open"
    >
      <PIcon class="p-step__icon" :name="step.icon" :size="13" />
      <span class="p-step__label">{{ step.label }}</span>
      <span v-if="step.target" class="p-step__target">{{ maskText(step.target) }}</span>
      <span class="p-step__end">
        <span v-if="took" class="p-step__took">{{ took }}</span>
        <span class="p-step__dot" role="img" :aria-label="step.state && step.status === 'failed' ? `${STATUS.failed}: ${step.state}` : STATUS[step.status]" />
      </span>
    </button>

    <div v-if="open" class="p-step__detail">
      <section v-if="args" class="p-step__block">
        <header>
          <span>Arguments</span>
          <button type="button" class="p-step__copy" aria-label="Copy arguments" @click="copy(args, 'Arguments')"><PIcon name="copy" :size="12" /></button>
        </header>
        <pre>{{ args }}</pre>
      </section>

      <section v-if="result" class="p-step__block">
        <header>
          <span>Result<template v-if="step.state && step.state !== 'ok'"> · {{ step.state.replace(/_/g, ' ') }}</template></span>
          <button type="button" class="p-step__copy" aria-label="Copy result" @click="copy(result, 'Result')"><PIcon name="copy" :size="12" /></button>
        </header>
        <pre>{{ result }}</pre>
      </section>

      <div v-if="step.refs.length" class="p-step__refs">
        <PAgentRefChip v-for="item in step.refs" :key="`${item.kind}:${item.id}`" :item="item" />
      </div>
    </div>
  </div>
</template>

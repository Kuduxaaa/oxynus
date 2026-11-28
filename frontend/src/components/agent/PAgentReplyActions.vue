<script setup lang="ts">
/**
 * The actions under a completed agent reply: Copy (the reply's Markdown
 * as shown, credentials masked) and Quote (into the composer as a
 * Markdown quote). 28px icon buttons on the reply's text edge, each
 * with a tooltip that also opens on keyboard focus; shown on hover or
 * focus within the turn and always under the latest reply. Plain
 * buttons, so Tab reaches them and Enter or Space runs them.
 */

import { ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PTooltip from '@/components/atoms/PTooltip.vue'
import { useAgentComposerStore } from '@/stores/agentComposer'
import { useUiStore } from '@/stores/ui'

interface Props {
  markdown: string
  latest?:  boolean
}

const props = withDefaults(defineProps<Props>(), {
  latest: false,
})

const composer = useAgentComposerStore()
const ui = useUiStore()

const copied = ref<boolean>(false)

let timer: number | undefined

async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(props.markdown)
    copied.value = true
    window.clearTimeout(timer)
    timer = window.setTimeout(() => (copied.value = false), 1600)
  } catch (error) {
    ui.fail(error)
  }
}
</script>

<template>
  <div class="p-reply-actions" :class="{ 'is-latest': latest }" role="group" aria-label="Reply actions">
    <PTooltip :label="copied ? 'Copied' : 'Copy as Markdown'" position="bottom">
      <button type="button" class="p-reply-actions__btn" :class="{ 'is-done': copied }" :aria-label="copied ? 'Copied' : 'Copy reply as Markdown'" @click="copy">
        <PIcon :name="copied ? 'check' : 'copy'" :size="15" />
      </button>
    </PTooltip>
    <PTooltip label="Quote in the composer" position="bottom">
      <button type="button" class="p-reply-actions__btn" aria-label="Quote reply in the composer" @click="composer.quote(markdown, null)">
        <PIcon name="comment" :size="15" />
      </button>
    </PTooltip>
  </div>
</template>

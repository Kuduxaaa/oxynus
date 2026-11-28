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
import { t } from '@/i18n'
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
  <div class="p-reply-actions" :class="{ 'is-latest': latest }" role="group" :aria-label="t('agent.reply.actions')">
    <PTooltip :label="copied ? t('agent.reply.copied') : t('agent.reply.copyMd')" position="bottom">
      <button type="button" class="p-reply-actions__btn" :class="{ 'is-done': copied }" :aria-label="copied ? t('agent.reply.copied') : t('agent.reply.copyReply')" @click="copy">
        <PIcon :name="copied ? 'check' : 'copy'" :size="15" />
      </button>
    </PTooltip>
    <PTooltip :label="t('agent.reply.quote')" position="bottom">
      <button type="button" class="p-reply-actions__btn" :aria-label="t('agent.reply.quoteReply')" @click="composer.quote(markdown, null)">
        <PIcon name="comment" :size="15" />
      </button>
    </PTooltip>
  </div>
</template>

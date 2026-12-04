<script setup lang="ts">
/**
 * The composer under a conversation: attached references as chips over
 * one rounded field that starts a single line tall and grows with the
 * draft (to 40% of the window), with + on the left (starts a `[[`
 * mention of a request, finding, note or target) and the agent, the
 * model of a provider and one round button on the right of the same
 * row: Send (Enter), which becomes Stop (Escape) while the agent works
 * and the field is empty. Skills are not picked here: the agent finds
 * the ones that fit with `skill_suggest`. Sharing lives in the header's chips.
 * On the page (not `compact`) one faint line under it says how to read
 * replies. The draft lives in the composer store, so it follows the
 * conversation between the Agent page and the panel.
 */

import { computed, nextTick, ref, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { activeLocale, t } from '@/i18n'
import { useAgentComposerStore } from '@/stores/agentComposer'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { useAgentRosterStore } from '@/stores/agentRoster'
import { useUiStore } from '@/stores/ui'
import { isProviderAgent } from '@/utils/agent/sharing'
import PAgentComposerEditor from './PAgentComposerEditor.vue'
import PAgentModelPick from './PAgentModelPick.vue'
import PAgentPicker from './PAgentPicker.vue'
import PAgentRefChip from './PAgentRefChip.vue'
import './agent-composer.css'

interface Props {
  running:   boolean
  agentName: string
  compact?:  boolean
}

const props = withDefaults(defineProps<Props>(), {
  compact: false,
})

const emit = defineEmits<{ submit: [text: string]; stop: [] }>()

const composer = useAgentComposerStore()
const conversations = useAgentConversationsStore()
const roster = useAgentRosterStore()
const ui = useUiStore()

const editor = ref<InstanceType<typeof PAgentComposerEditor> | null>(null)

const text = computed<string>({
  get: () => composer.draft.text,
  set: (value) => composer.setText(value),
})

const agent = computed(() => roster.byId(conversations.agentId))
const provider = computed<boolean>(() => isProviderAgent(agent.value))
const empty = computed<boolean>(() => !text.value.trim() && !composer.draft.refs.length)
const stoppable = computed<boolean>(() => props.running && empty.value)
const placeholder = computed<string>(() => (agent.value ? t('agent.composer.placeholder', { name: props.agentName }) : t('agent.composer.placeholderAny')))

function submit(): void {
  if (!empty.value) {
    emit('submit', text.value)
  }
}

function escape(): void {
  if (props.running) {
    emit('stop')
  }
}

/**
 * Files become vault files with the File Workspace; until then a drop
 * says so instead of pretending.
 */
function onDrop(event: DragEvent): void {
  if (event.dataTransfer?.files.length) {
    event.preventDefault()
    ui.notify(t('agent.toasts.filesLater'))
  }
}

watch(() => composer.focusTick, async () => {
  await nextTick()
  editor.value?.focus()
})

defineExpose({ focus: () => editor.value?.focus() })
</script>

<template>
  <div class="p-composer-wrap" :class="{ 'is-compact': compact }">
    <form class="p-composer" @submit.prevent="submit" @dragover.prevent @drop="onDrop">
      <div v-if="composer.draft.refs.length" class="p-composer__chips" :aria-label="t('agent.composer.attached')">
        <PAgentRefChip v-for="item in composer.draft.refs" :key="`${item.kind}:${item.id}`" :item="item" removable @remove="composer.detach(item)" />
      </div>

      <div class="p-composer__row">
        <button type="button" class="p-composer__plus" :title="t('agent.composer.mention')" :aria-label="t('agent.composer.mentionLabel')" @click="editor?.mention()">
          <PIcon name="plus" :size="16" />
        </button>

        <PAgentComposerEditor :key="`${composer.key}-${agentName}-${activeLocale()}`" ref="editor" v-model="text" class="p-composer__editor" :placeholder="placeholder" @submit="submit" @escape="escape" />

        <span class="p-composer__tools">
          <PAgentPicker />
          <PAgentModelPick v-if="provider && agent" :agent="agent" />

          <button
            v-if="stoppable"
            type="button"
            class="p-composer__send is-stop"
            :title="t('agent.composer.stopTitle')"
            :aria-label="t('agent.composer.stop')"
            @click="emit('stop')"
          >
            <span class="p-composer__stop-square" aria-hidden="true" />
          </button>

          <button v-else type="submit" class="p-composer__send" :disabled="empty" :title="t('agent.composer.sendTitle')" :aria-label="t('agent.composer.send')">
            <PIcon name="arrow-up" :size="15" :stroke-width="2.2" />
          </button>
        </span>
      </div>
    </form>

    <p v-if="!compact" class="p-composer__hint">{{ t('agent.composer.hint') }}</p>
  </div>
</template>

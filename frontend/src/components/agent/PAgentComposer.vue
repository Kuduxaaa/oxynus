<script setup lang="ts">
/**
 * The composer under a conversation: attached references as chips, the
 * writing surface (`[[` mentions), the agent, whether the view is shared
 * with it, and Send (Enter) or Stop (Escape) while work runs. In the
 * panel (`compact`) the sharing state lives in the line under the
 * header, so the bar keeps only the agent and Send, and the placeholder
 * is short enough to read whole. The draft lives in the composer store,
 * so it follows the conversation between the Agent page and the panel.
 */

import { computed, nextTick, ref, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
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

const sharing = computed<boolean>(() => conversations.active?.share_context ?? true)
const agent = computed(() => roster.byId(conversations.agentId))
const provider = computed<boolean>(() => isProviderAgent(agent.value))
const empty = computed<boolean>(() => !text.value.trim() && !composer.draft.refs.length)
const placeholder = computed<string>(() => (props.compact ? `Message ${props.agentName}…  [[ to mention` : `Message ${props.agentName}…  [[ to mention a request, finding or note`))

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
    ui.notify('Attaching files arrives with Vault Files. Attach research objects from their menus for now.')
  }
}

watch(() => composer.focusTick, async () => {
  await nextTick()
  editor.value?.focus()
})

defineExpose({ focus: () => editor.value?.focus() })
</script>

<template>
  <form class="p-composer" :class="{ 'is-compact': compact }" @submit.prevent="submit" @dragover.prevent @drop="onDrop">
    <div v-if="composer.draft.refs.length" class="p-composer__chips" aria-label="Attached">
      <PAgentRefChip v-for="item in composer.draft.refs" :key="`${item.kind}:${item.id}`" :item="item" removable @remove="composer.detach(item)" />
    </div>

    <PAgentComposerEditor :key="`${composer.key}-${agentName}`" ref="editor" v-model="text" class="p-composer__editor" :placeholder="placeholder" @submit="submit" @escape="escape" />

    <div class="p-composer__bar">
      <PAgentPicker />
      <PAgentModelPick v-if="provider && agent" :agent="agent" />

      <span v-if="!compact" class="p-composer__share" :class="{ 'is-paused': !sharing }" :title="sharing ? (provider ? 'The model receives a redacted view of this window; you confirm it before the first message' : 'The agent can read what this window shows, by reference') : 'Context sharing is paused for this conversation'">
        <PIcon :name="sharing ? 'eye' : 'lock'" :size="12" />
        {{ sharing ? 'Sharing view' : 'Sharing paused' }}
      </span>

      <span class="p-composer__spacer" />

      <button v-if="running" type="button" class="p-composer__stop" title="Stop the running task (Escape)" @click="emit('stop')">
        <PIcon name="stop" :size="12" />
        Stop
      </button>

      <button type="submit" class="p-composer__send" :disabled="empty" title="Send (Enter) · new line (Shift+Enter)" aria-label="Send">
        <PIcon name="send" :size="14" :stroke-width="2" />
      </button>
    </div>
  </form>
</template>

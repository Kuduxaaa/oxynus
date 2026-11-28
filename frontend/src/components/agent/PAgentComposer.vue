<script setup lang="ts">
/**
 * The composer under a conversation: attached references as chips over
 * one rounded field that starts a single line tall and grows with the
 * draft (to 40% of the window), with + on the left (starts a `[[`
 * mention of a request, finding, note or target) and the agent, the
 * model of a provider, Stop (Escape) while work runs and Send (Enter)
 * on the right of the same row. Sharing lives in the header's chips.
 * On the page (not `compact`) one faint line under it says how to read
 * replies. The draft lives in the composer store, so it follows the
 * conversation between the Agent page and the panel.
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

const agent = computed(() => roster.byId(conversations.agentId))
const provider = computed<boolean>(() => isProviderAgent(agent.value))
const empty = computed<boolean>(() => !text.value.trim() && !composer.draft.refs.length)
const placeholder = computed<string>(() => `Message ${props.agentName}…  [[ to mention`)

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
  <div class="p-composer-wrap" :class="{ 'is-compact': compact }">
    <form class="p-composer" @submit.prevent="submit" @dragover.prevent @drop="onDrop">
      <div v-if="composer.draft.refs.length" class="p-composer__chips" aria-label="Attached">
        <PAgentRefChip v-for="item in composer.draft.refs" :key="`${item.kind}:${item.id}`" :item="item" removable @remove="composer.detach(item)" />
      </div>

      <div class="p-composer__row">
        <button type="button" class="p-composer__plus" title="Mention a request, finding, note or target ([[)" aria-label="Mention an object" @click="editor?.mention()">
          <PIcon name="plus" :size="16" />
        </button>

        <PAgentComposerEditor :key="`${composer.key}-${agentName}`" ref="editor" v-model="text" class="p-composer__editor" :placeholder="placeholder" @submit="submit" @escape="escape" />

        <span class="p-composer__tools">
          <PAgentPicker />
          <PAgentModelPick v-if="provider && agent" :agent="agent" />

          <button v-if="running" type="button" class="p-composer__stop" title="Stop the running task (Escape)" @click="emit('stop')">
            <PIcon name="stop" :size="12" />
            Stop
          </button>

          <button type="submit" class="p-composer__send" :disabled="empty" title="Send (Enter) · new line (Shift+Enter)" aria-label="Send">
            <PIcon name="send" :size="14" :stroke-width="2" />
          </button>
        </span>
      </div>
    </form>

    <p v-if="!compact" class="p-composer__hint">Agents read objects through their grants; treat replies as research notes.</p>
  </div>
</template>

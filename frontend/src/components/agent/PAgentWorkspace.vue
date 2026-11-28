<script setup lang="ts">
/**
 * The open conversation with its composer, the same in the Agent page
 * and the panel (`compact` there): the start of a new conversation, the
 * honest empty state when no agent works in the vault, the rows, and the
 * composer that sends, stops and keeps the draft (an archived
 * conversation offers Restore instead). Before a provider conversation
 * shares anything, the confirmation card shows what it will receive.
 */

import { computed, ref } from 'vue'
import { useAgentSession } from '@/composables/useAgentSession'
import { t } from '@/i18n'
import PAgentComposer from './PAgentComposer.vue'
import PAgentEmpty from './PAgentEmpty.vue'
import PAgentShareConfirm from './PAgentShareConfirm.vue'
import PAgentStart from './PAgentStart.vue'
import PAgentThread from './PAgentThread.vue'

interface Props {
  compact?: boolean
}

withDefaults(defineProps<Props>(), {
  compact: false,
})

const session = useAgentSession()

const composer = ref<InstanceType<typeof PAgentComposer> | null>(null)
const thread = ref<InstanceType<typeof PAgentThread> | null>(null)

const agentName = computed<string>(() => session.agent.value?.display_name ?? t('agent.composer.theAgent'))
const noAgents = computed<boolean>(() => session.roster.loaded && !session.roster.forVault.length && !session.active.value)

async function submit(text: string): Promise<void> {
  if (await session.submit(text)) {
    void thread.value?.follow(true)
  }
}

defineExpose({ focus: () => composer.value?.focus() })
</script>

<template>
  <div class="p-agent-ws">
    <PAgentEmpty v-if="noAgents" :compact="compact" />

    <template v-else>
      <PAgentThread
        ref="thread"
        :rows="session.rows.value"
        :agent-name="agentName"
        :online="session.online.value"
        :external="session.agent.value?.connection_type !== 'provider'"
        :loading="session.loading.value"
        :compact="compact"
      >
        <template #empty>
          <PAgentStart :agent="session.agent.value" :compact="compact" />
        </template>
      </PAgentThread>

      <p v-if="session.active.value?.archived_at" class="p-agent-ws__archived">
        {{ t('agent.conversation.archived') }}
        <button type="button" @click="session.conversations.update(session.active.value.id, { archived: false })">{{ t('agent.conversation.restore') }}</button>
      </p>

      <template v-else>
        <PAgentShareConfirm :class="{ 'is-compact': compact }" />

        <PAgentComposer
          ref="composer"
          :running="session.running.value"
          :agent-name="agentName"
          :compact="compact"
          @submit="submit"
          @stop="session.stop"
        />
      </template>
    </template>
  </div>
</template>

<style scoped>
.p-agent-ws__archived {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin: 0 0 18px;
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-agent-ws__archived button {
  font-weight: 600;
  color: var(--fg);
  text-decoration: underline;
  text-decoration-color: var(--line-strong);
  text-underline-offset: 3px;
}

.p-agent-ws {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
</style>

/**
 * The conversation open in the Agent page and the agent panel, from the
 * shared stores: loading what is needed once, the rows to draw, whether
 * a reply is streaming or work is running, and sending (a new
 * conversation is created by its first message, its draft moves with
 * it). Both views call this, so they show and drive the same state.
 */

import { computed, onMounted, watch } from 'vue'
import type { Conversation } from '@/api/bridgeTypes'
import { useAgentComposerStore } from '@/stores/agentComposer'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { useAgentMessagesStore } from '@/stores/agentMessages'
import { isOnline, useAgentRosterStore } from '@/stores/agentRoster'
import { useAgentWorkStore } from '@/stores/agentWork'
import { useUiStore } from '@/stores/ui'
import { messageRefs } from '@/utils/agent/refs'
import { timeline, titleFrom, type TimelineRow } from '@/utils/agent/timeline'

export function useAgentSession() {
  const roster = useAgentRosterStore()
  const conversations = useAgentConversationsStore()
  const messages = useAgentMessagesStore()
  const work = useAgentWorkStore()
  const composer = useAgentComposerStore()
  const ui = useUiStore()

  const active = computed<Conversation | null>(() => conversations.active)
  const agent = computed(() => roster.byId(conversations.agentId))
  const online = computed<boolean>(() => isOnline(agent.value))

  const rows = computed<TimelineRow[]>(() => {
    const id = conversations.activeId

    if (id === null) {
      return []
    }

    return timeline(messages.byConversation[id] ?? [], work.tasksOf(id), messages.pending[id] ?? [])
  })

  const streaming = computed<boolean>(() => rows.value.some((row) => row.kind === 'message' && row.message.streaming))
  const running = computed<boolean>(() => conversations.activeId !== null && work.openTasksOf(conversations.activeId).length > 0)
  const loading = computed<boolean>(() => conversations.activeId !== null && Boolean(messages.loading[conversations.activeId]) && !rows.value.length)

  onMounted(() => {
    if (!roster.loaded) {
      void roster.load()
    }

    if (!conversations.loaded) {
      void conversations.load()
    }

    if (!work.loaded) {
      void work.load()
    }
  })

  watch(() => conversations.activeId, (id) => id !== null && void messages.ensure(id), { immediate: true })

  /**
   * Send the draft; creates the conversation first when it is new.
   */
  async function submit(text: string): Promise<boolean> {
    const refs = messageRefs(composer.draft.refs, text)

    if (!text.trim() && !refs.length) {
      return false
    }

    let id = conversations.activeId

    if (id === null) {
      if (!conversations.agentId) {
        ui.notify('Connect an agent first: Settings → Connections', 'danger')

        return false
      }

      try {
        const created = await conversations.create(conversations.agentId, titleFrom(text))

        composer.adopt(created.id)
        messages.byConversation[created.id] = []
        id = created.id
      } catch (error) {
        ui.fail(error)

        return false
      }
    }

    composer.clear(String(id))
    await messages.send(id, text.trim(), refs)

    return true
  }

  /**
   * Stop the conversation's running work.
   */
  function stop(): void {
    if (conversations.activeId !== null) {
      void work.stop(conversations.activeId)
    }
  }

  return { roster, conversations, messages, work, composer, active, agent, online, rows, streaming, running, loading, submit, stop }
}

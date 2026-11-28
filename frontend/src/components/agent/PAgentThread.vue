<script setup lang="ts">
/**
 * The open conversation's rows, in the shared stores: messages, tasks
 * and sends in flight. It follows the newest text while the reader is
 * at the bottom (streams, cards that grow, expanded rows included) and leaves the scroll alone when they
 * scrolled up. A polite live region announces completed replies.
 */

import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import { useAgentMessagesStore } from '@/stores/agentMessages'
import { useAgentWorkStore } from '@/stores/agentWork'
import type { TimelineRow } from '@/utils/agent/timeline'
import { messageShape } from '@/utils/agent/activity'
import { displayText } from '@/utils/agent/stream'
import PAgentActivity from './PAgentActivity.vue'
import PAgentApproval from './PAgentApproval.vue'
import PAgentPendingTurn from './PAgentPendingTurn.vue'
import PAgentTask from './PAgentTask.vue'
import PAgentTurn from './PAgentTurn.vue'
import './agent-thread.css'

interface Props {
  rows:      TimelineRow[]
  agentName: string
  online:    boolean
  loading:   boolean
  compact?:  boolean
}

const props = withDefaults(defineProps<Props>(), {
  compact: false,
})

const conversations = useAgentConversationsStore()
const messages = useAgentMessagesStore()
const work = useAgentWorkStore()

const scroller = ref<HTMLElement | null>(null)
const column = ref<HTMLElement | null>(null)
const pinned = ref<boolean>(true)

const streamed = computed<number>(() => props.rows.reduce((sum, row) => sum + (row.kind === 'message' ? messages.streams[row.message.id]?.text.length ?? 0 : 0), 0))

function text(row: Extract<TimelineRow, { kind: 'message' }>): string {
  return displayText(row.message.content, row.message.streaming, messages.streams[row.message.id])
}

/**
 * Decide the approval behind a request message.
 */
function decide(messageId: number, decision: 'approve' | 'deny'): void {
  const approval = work.approvalFor(messageId)

  if (approval) {
    void work.decide(approval.id, decision)
  }
}

function onScroll(): void {
  const element = scroller.value

  if (element) {
    pinned.value = element.scrollHeight - element.scrollTop - element.clientHeight < 48
  }
}

async function follow(force = false): Promise<void> {
  await nextTick()

  if (scroller.value && (pinned.value || force)) {
    scroller.value.scrollTop = scroller.value.scrollHeight
  }
}

watch(() => [props.rows.length, streamed.value], () => void follow())
watch(() => conversations.activeId, () => {
  pinned.value = true
  void follow(true)
}, { immediate: true })

let observer: ResizeObserver | null = null

onMounted(() => {
  observer = new ResizeObserver(() => void follow())

  if (column.value) {
    observer.observe(column.value)
  }
})

onBeforeUnmount(() => observer?.disconnect())

defineExpose({ follow })
</script>

<template>
  <div ref="scroller" class="p-thread" :class="{ 'is-compact': compact }" role="log" aria-label="Conversation" @scroll.passive="onScroll">
    <div ref="column" class="p-thread__column">
      <slot v-if="!rows.length && !loading" name="empty" />

      <template v-for="row in rows" :key="row.key">
        <PAgentPendingTurn
          v-if="row.kind === 'pending'"
          :pending="row.pending"
          @retry="messages.resend(row.pending.conversationId, row.pending.localId)"
          @discard="messages.discard(row.pending.conversationId, row.pending.localId)"
        />

        <PAgentTask
          v-else-if="row.kind === 'task'"
          :task="row.task"
          @pause="work.pause(row.task.id)"
          @resume="work.resume(row.task.id)"
          @cancel="work.cancel(row.task.id)"
        />

        <PAgentApproval
          v-else-if="messageShape(row.message) === 'approval'"
          :approval="work.approvalFor(row.message.id)"
          :fallback="row.message.content"
          @decide="(decision) => decide(row.message.id, decision)"
        />

        <PAgentActivity v-else-if="messageShape(row.message) === 'activity'" :message="row.message" :text="text(row)" />

        <PAgentTurn
          v-else
          :message="row.message"
          :text="text(row)"
          :gap="messages.streams[row.message.id]?.gap"
          :agent-name="agentName"
          :online="online"
          @retry="messages.retry(row.message)"
        />
      </template>
    </div>

    <p class="sr-only" aria-live="polite">{{ messages.announcement }}</p>
  </div>
</template>

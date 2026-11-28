<script setup lang="ts">
/**
 * The agent panel on the right of every page (Ctrl+., the rail, the
 * palette, any "Attach to conversation"): the same conversation, stream
 * and draft as the Agent page, in a narrower measure. A calm header
 * holds the conversation switcher and three quiet actions; under it one
 * line says what the agent sees of this window, with labelled Sharing
 * and Navigate chips for the open conversation. Resized from its left
 * edge and remembered; in a compact window it slides over the page
 * instead of narrowing it; the conversation keeps going while it is
 * closed or while you navigate.
 */

import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import PResizeHandle from '@/components/atoms/PResizeHandle.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useAgentPanel } from '@/composables/usePanels'
import { useViewport } from '@/composables/useViewport'
import { useAgentComposerStore } from '@/stores/agentComposer'
import { useAgentConversationsStore } from '@/stores/agentConversations'
import PAgentNavigateSwitch from '@/components/uicontrol/PAgentNavigateSwitch.vue'
import PAgentSees from './PAgentSees.vue'
import PAgentWorkspace from './PAgentWorkspace.vue'
import './agent-panel.css'

const panel = useAgentPanel()
const { compact } = useViewport()
const conversations = useAgentConversationsStore()
const composer = useAgentComposerStore()
const router = useRouter()

const workspace = ref<InstanceType<typeof PAgentWorkspace> | null>(null)

const shown = computed<boolean>(() => !panel.collapsed.value || panel.dragging.value)
const recent = computed(() => conversations.items.slice(0, 12))
const title = computed<string>(() => conversations.active?.title ?? 'New conversation')

function openPage(): void {
  void router.push({ path: '/agent', query: conversations.activeId ? { conversation: String(conversations.activeId) } : {} })
}

function startNew(): void {
  conversations.startNew()
  composer.focusTick += 1
}

watch(() => panel.collapsed.value, (collapsed) => !collapsed && (composer.focusTick += 1))
</script>

<template>
  <Transition name="p-agent-panel">
    <aside
      v-if="shown"
      class="p-agent-panel"
      :class="{ 'is-dragging': panel.dragging.value, 'is-overlay': compact }"
      :style="{ width: `${panel.width.value}px`, opacity: panel.presence.value, '--panel-w': `${Math.max(panel.width.value, panel.size.value)}px` }"
      aria-label="Agent panel"
    >
      <PResizeHandle :panel="panel" edge="start" label="Resize agent panel" />

      <header class="p-agent-panel__head">
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <button type="button" class="p-agent-panel__title" aria-label="Switch conversation">
              <span>{{ title }}</span>
              <PIcon name="chevrons-up-down" :size="12" />
            </button>
          </DropdownMenuTrigger>

          <DropdownMenuContent align="start" :side-offset="6" class="w-72">
            <DropdownMenuItem @select="startNew"><PIcon name="plus" :size="14" />New conversation</DropdownMenuItem>
            <DropdownMenuSeparator v-if="recent.length" class="bg-hair" />
            <DropdownMenuLabel v-if="recent.length" class="p-agent-panel__label">Recent</DropdownMenuLabel>
            <DropdownMenuItem v-for="item in recent" :key="item.id" @select="conversations.select(item.id)">
              <PIcon :name="item.id === conversations.activeId ? 'check' : 'comment'" :size="14" />
              <span class="p-agent-panel__item">{{ item.title }}</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        <span class="p-agent-panel__spacer" />

        <button type="button" class="p-agent-panel__icon" title="New conversation" aria-label="New conversation" @click="startNew">
          <PIcon name="plus" :size="14" />
        </button>
        <button type="button" class="p-agent-panel__icon" title="Open in the Agent page (G A)" aria-label="Open in the Agent page" @click="openPage">
          <PIcon name="external" :size="14" />
        </button>
        <button type="button" class="p-agent-panel__icon" title="Close (Ctrl+.)" aria-label="Close agent panel" @click="panel.toggle()">
          <PIcon name="close" :size="14" />
        </button>
      </header>

      <PAgentSees>
        <PAgentNavigateSwitch v-if="conversations.active" :conversation-id="conversations.active.id" chip />
      </PAgentSees>

      <PAgentWorkspace ref="workspace" compact />
    </aside>
  </Transition>
</template>

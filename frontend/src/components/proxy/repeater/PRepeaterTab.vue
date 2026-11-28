<script setup lang="ts">
/**
 * One Repeater tab: status dot (spinning while sending), method, and the
 * custom name or the path. Double-click renames in place (Enter or blur
 * commits, Escape cancels, F2 too); middle click or the hover × closes;
 * the right-click menu (or Shift+F10, `tabMenu`) renames, duplicates,
 * copies its link, attaches it to the agent conversation, closes it or
 * reopens the last closed tab.
 */

import { computed, nextTick, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { TabSummary } from '@/api/repeaterTypes'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { onMenuKey } from '@/utils/menuKey'
import { tabMenu, type TabAction } from '@/utils/menus/proxy'
import { maskUrl } from '@/utils/secrets'
import { tabInfo, tabStatusClass } from '@/utils/repeater'

interface Props {
  tab:      TabSummary
  active:   boolean
  renaming: boolean
  sending:  boolean
  error:    string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  select:       []
  rename:       []
  finishRename: [value: string]
  cancelRename: []
  duplicate:    []
  close:        []
  reopen:       []
}>()

const menu = useObjectMenu()
const items = tabMenu()

const info = computed(() => tabInfo(props.tab))
const status = computed<string>(() => tabStatusClass(props.tab.last_send, props.error))
const label = computed<string>(() => props.tab.name ?? `${info.value.method} ${info.value.host ?? ''}`.trim())

function run(action: TabAction): void {
  switch (action) {
    case 'rename':    emit('rename'); break
    case 'duplicate': emit('duplicate'); break
    case 'link':      void menu.copyLink('repeater', props.tab.id); break
    case 'attach':    menu.attach('repeater_tab', props.tab.id, label.value); break
    case 'close':     emit('close'); break
    case 'reopen':    emit('reopen'); break
  }
}

/**
 * Focus the name field once a rename starts, after the menu that may
 * have started it has closed.
 */
watch(() => props.renaming, async (on) => {
  if (on) {
    await nextTick()
    requestAnimationFrame(() => {
      const field = document.querySelector<HTMLInputElement>(`[data-rename="${props.tab.id}"]`)

      field?.focus()
      field?.select()
    })
  }
})

function onKey(event: KeyboardEvent): void {
  if (event.key === 'F2' && event.target === event.currentTarget) {
    event.preventDefault()
    emit('rename')
  } else {
    onMenuKey(event)
  }
}

const title = computed<string | undefined>(() => (info.value.host ? `${info.value.method} ${info.value.host}${maskUrl(info.value.path)}` : undefined))
</script>

<template>
  <ContextMenu :modal="false">
    <ContextMenuTrigger as-child>
      <div
        class="p-repeater__tab"
        :class="{ 'is-active': active }"
        role="tab"
        :aria-selected="active"
        tabindex="0"
        :title="title"
        @click="emit('select')"
        @dblclick="emit('rename')"
        @auxclick.middle="emit('close')"
        @keydown.enter="emit('select')"
        @keydown="onKey"
      >
        <span class="p-repeater__dot" :class="status">
          <span v-if="sending" class="p-repeater__spin" />
        </span>

        <span class="p-repeater__method tok-method" :class="`tok-method-${info.method.toLowerCase()}`">{{ info.method }}</span>

        <input
          v-if="renaming"
          class="p-repeater__rename"
          :data-rename="tab.id"
          :value="tab.name ?? info.path"
          aria-label="Tab name"
          @keydown.enter="emit('finishRename', ($event.target as HTMLInputElement).value)"
          @keydown.esc="emit('cancelRename')"
          @blur="emit('finishRename', ($event.target as HTMLInputElement).value)"
          @click.stop
        />
        <span v-else class="p-repeater__name">{{ tab.name ?? maskUrl(info.path) }}</span>

        <span v-if="tab.send_count" class="p-repeater__count" :title="`${tab.send_count} sends`">{{ tab.send_count }}</span>

        <button type="button" class="p-repeater__close" aria-label="Close tab" @click.stop="emit('close')">
          <PIcon name="close" :size="11" />
        </button>
      </div>
    </ContextMenuTrigger>

    <PObjectMenu :items="items" :label="label" mono @pick="run" />
  </ContextMenu>
</template>

<style scoped src="./repeater-tab.css"></style>

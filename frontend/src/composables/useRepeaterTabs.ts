/**
 * Tab state of the Repeater: the open requests, which one is active and
 * being renamed, and sending a tab through the backend.
 */

import { computed, nextTick, ref } from 'vue'
import type { FlowDetail } from '@/api/types'
import { useProxyStore } from '@/stores/proxy'
import { flowToRaw, NEW_REQUEST, parseRepeaterRequest, type Parsed, type RepeaterTab } from '@/utils/repeater'

/**
 * Create the Repeater tab state. Each call owns its own tabs.
 */
export function useRepeaterTabs() {
  const proxy = useProxyStore()

  const tabs = ref<RepeaterTab[]>([])
  const activeId = ref<number | null>(null)
  const renamingId = ref<number | null>(null)

  let nextId = 1

  const active = computed<RepeaterTab | undefined>(() => tabs.value.find((tab) => tab.id === activeId.value))

  const parsed = computed<Parsed>(() => (active.value ? parseRepeaterRequest(active.value.raw, active.value.scheme) : { input: null, error: null }))

  const count = computed<number>(() => tabs.value.length)

  function addTab(raw = NEW_REQUEST, scheme = 'https', note: string | null = null): RepeaterTab {
    const tab: RepeaterTab = { id: nextId++, name: null, scheme, raw, note, response: null, error: null, sending: false }

    tabs.value.push(tab)
    activeId.value = tab.id

    return tabs.value[tabs.value.length - 1] as RepeaterTab
  }

  function closeTab(id: number): void {
    const index = tabs.value.findIndex((tab) => tab.id === id)

    tabs.value = tabs.value.filter((tab) => tab.id !== id)

    if (activeId.value === id) {
      activeId.value = tabs.value[Math.min(index, tabs.value.length - 1)]?.id ?? null
    }
  }

  async function startRename(tab: RepeaterTab): Promise<void> {
    renamingId.value = tab.id

    await nextTick()
    document.querySelector<HTMLInputElement>(`[data-rename="${tab.id}"]`)?.select()
  }

  function finishRename(tab: RepeaterTab, value: string): void {
    tab.name = value.trim() || null
    renamingId.value = null
  }

  async function sendTab(tab: RepeaterTab): Promise<void> {
    const { input, error } = parseRepeaterRequest(tab.raw, tab.scheme)

    if (!input) {
      tab.error = error ?? 'Write a request first'

      return
    }

    tab.sending = true
    tab.error = null

    try {
      tab.response = await proxy.replay(input)
    } catch (failure) {
      tab.response = null
      tab.error = failure instanceof Error ? failure.message : 'Replay failed'
    } finally {
      tab.sending = false
    }
  }

  /**
   * Open a captured flow in a new tab, optionally sending it right away.
   */
  function open(flow: FlowDetail, send = false): void {
    const { raw, note } = flowToRaw(flow)
    const tab = addTab(raw, flow.scheme, note)

    if (send) {
      void sendTab(tab)
    }
  }

  function send(): void {
    if (active.value && !active.value.sending) {
      void sendTab(active.value)
    }
  }

  return {
    tabs,
    activeId,
    renamingId,
    active,
    parsed,
    count,
    addTab,
    closeTab,
    startRename,
    finishRename,
    open,
    send,
  }
}

/**
 * Agent interface control in this window (`docs/agents/ui-control.md`):
 * the highlight and the row selection an agent asked for, waiting for
 * the view that shows them, and the per-conversation "Let agents
 * navigate" switch (on unless the user turned it off for a
 * conversation; an interface preference, so it lives in localStorage).
 *
 * A view that applies a request reports back (`applied`), so the agent
 * learns whether its text was found; nobody answering in time counts
 * as unknown.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useLocalStorage } from '@vueuse/core'
import type { UiHighlightSpec } from '@/api/uiControlTypes'

export const REPORT_WAIT_MS = 2500

export interface AgentMark extends UiHighlightSpec {
  key:  string
  tick: number
}

export interface AgentSelection {
  module: string
  ids:    number[]
  tick:   number
}

export const useUiControlStore = defineStore('uiControl', () => {
  const mark = ref<AgentMark | null>(null)
  const selection = ref<AgentSelection | null>(null)
  const off = useLocalStorage<number[]>('phantom.agent.navigateOff', [])

  const waiting = new Map<number, (value: number | boolean | null) => void>()

  let tick = 0

  /**
   * Whether agents may drive this window for a conversation.
   */
  function allows(conversationId: number): boolean {
    return !off.value.includes(conversationId)
  }

  /**
   * Turn "Let agents navigate" on or off for a conversation.
   */
  function setAllowed(conversationId: number, allowed: boolean): void {
    const rest = off.value.filter((id) => id !== conversationId)

    off.value = allowed ? rest : [...rest, conversationId]
  }

  function wait(id: number): Promise<number | boolean | null> {
    return new Promise((resolve) => {
      waiting.set(id, resolve)
      window.setTimeout(() => settle(id, null), REPORT_WAIT_MS)
    })
  }

  function settle(id: number, value: number | boolean | null): void {
    const resolve = waiting.get(id)

    if (resolve) {
      waiting.delete(id)
      resolve(value)
    }
  }

  /**
   * Ask the view showing `key` (`note:4`, `flow:812`) to highlight.
   *
   * Returns:
   *   Whether the text or lines were found; null when no view answered.
   */
  function highlight(key: string, spec: UiHighlightSpec): Promise<boolean | null> {
    tick += 1
    mark.value = { ...spec, key, tick }

    return wait(tick) as Promise<boolean | null>
  }

  /**
   * Ask a module to select rows.
   *
   * Returns:
   *   How many of them it shows; null when no view answered.
   */
  function select(module: string, ids: number[]): Promise<number | null> {
    tick += 1
    selection.value = { module, ids, tick }

    return wait(tick) as Promise<number | null>
  }

  /**
   * A view applied a request.
   */
  function applied(id: number, value: number | boolean): void {
    settle(id, value)
  }

  /**
   * Forget the highlight (Esc, a click elsewhere, another object).
   */
  function clearMark(): void {
    mark.value = null
  }

  return { mark, selection, off, allows, setAllowed, highlight, select, applied, clearMark }
})

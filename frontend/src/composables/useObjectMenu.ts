/**
 * The actions every object menu shares: copy a value, copy the object's
 * note reference (`[[kind:id]]`), and attach it to the agent
 * conversation. Each reports with a toast.
 */

import type { BridgeRefKind } from '@/api/bridgeTypes'
import { useAttachToAgent } from '@/composables/useAttachToAgent'
import { useUiStore } from '@/stores/ui'
import { noteRef } from '@/utils/menus/types'

export function useObjectMenu() {
  const ui = useUiStore()
  const agent = useAttachToAgent()

  /**
   * Put `text` on the clipboard and say so.
   */
  async function copy(text: string, message: string): Promise<void> {
    try {
      await navigator.clipboard.writeText(text)
      ui.notify(message)
    } catch (error) {
      ui.fail(error)
    }
  }

  /**
   * Copy the note reference of an object, to paste into a note.
   */
  function copyLink(kind: string, id: number): Promise<void> {
    return copy(noteRef(kind, id), 'Link copied; paste it into a note')
  }

  /**
   * Attach one research object to the open conversation.
   */
  function attach(kind: BridgeRefKind, id: number, label: string): void {
    agent.attach([{ kind, id, label: label.slice(0, 120) }])
  }

  return { ui, copy, copyLink, attach }
}

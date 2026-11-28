/**
 * The Proxy's part of the workspace context: which tool is on screen
 * (its module and page) and what that tool has open: the Repeater tab,
 * the Intruder attack, the comparison and its two requests. History
 * publishes its own part (filters, selection, rows) from its pane.
 */

import type { BridgeRef } from '@/api/bridgeTypes'
import type { ContextPart } from '@/utils/agent/context'
import type { ProxyTool } from '@/composables/useProxyTools'
import { useContextPart } from '@/composables/useWorkspaceContext'
import { useComparerStore } from '@/stores/comparer'
import { useIntruderStore } from '@/stores/intruder'
import { useRepeaterStore } from '@/stores/repeater'
import { maskText } from '@/utils/secrets'

const MODULES: Partial<Record<ProxyTool, string>> = {
  repeater: 'repeater',
  intruder: 'intruder',
  comparer: 'comparer',
}

export function useProxyContext(tool: () => ProxyTool): void {
  const repeater = useRepeaterStore()
  const intruder = useIntruderStore()
  const comparer = useComparerStore()

  function toolPart(current: ProxyTool): ContextPart {
    if (current === 'repeater' && repeater.active) {
      return { open: [{ kind: 'repeater_tab', id: repeater.active.id }], state: { tab: maskText(repeater.active.name ?? '').slice(0, 200) } }
    }

    if (current === 'intruder' && intruder.activeId !== null) {
      return { open: [{ kind: 'attack', id: intruder.activeId }], state: { status: intruder.current?.status ?? null } }
    }

    if (current === 'comparer') {
      const sides: BridgeRef[] = [comparer.ids.left, comparer.ids.right].filter((id): id is number => id !== null).map((id) => ({ kind: 'flow', id }))
      const open: BridgeRef[] = comparer.current ? [{ kind: 'comparison', id: comparer.current.id }] : []

      return { open: [...open, ...sides], state: { left: comparer.ids.left, right: comparer.ids.right } }
    }

    return {}
  }

  useContextPart('proxy', () => {
    const current = tool()

    return { module: MODULES[current] ?? 'proxy', page: `proxy/${current}`, ...toolPart(current) }
  })
}

/**
 * Adding or editing a Bridge connection in the AI composer: which
 * client it is for (Claude Code over the live channel, Codex, another
 * MCP client, or a custom Bridge client), then its name, permissions and
 * expiry, then the token, issued for every vault. The issued plaintext
 * goes straight to the composer's result view and is not kept here.
 */

import { ref } from 'vue'
import type { TokenIssued, TokenRead } from '@/api/connectionsTypes'
import { useConnectionsStore } from '@/stores/connections'
import type { BridgeClient } from './useAiComposer'
import { useTokenForm } from './useTokenForm'

export interface ClientChoice {
  key:         BridgeClient
  title:       string
  line:        string
  name:        string
  placeholder: string
  preset:      string
}

export const CLIENTS: ClientChoice[] = [
  {
    key:         'claude_code',
    title:       'Claude Code',
    line:        'Live channel: what you write on the Agent page arrives in your running Claude Code session, and it answers there with every Phantom tool.',
    name:        'Claude Code',
    placeholder: 'Claude Code on my laptop',
    preset:      'research_assistant',
  },
  {
    key:         'codex',
    title:       'Codex',
    line:        'Codex calls Phantom’s tools over MCP with a token, configured in its config.toml.',
    name:        'Codex',
    placeholder: 'Codex on my laptop',
    preset:      'read_only',
  },
  {
    key:         'mcp',
    title:       'Another MCP client',
    line:        'Cursor, Claude Desktop or any client that speaks MCP over HTTP or stdio calls Phantom’s tools with a token.',
    name:        'MCP client',
    placeholder: 'My MCP client',
    preset:      'read_only',
  },
  {
    key:         'custom',
    title:       'Custom Bridge client',
    line:        'Your own agent talks to the Agent Bridge API (conversations, tasks, approvals) with a token. See the Bridge protocol in the documentation.',
    name:        'Bridge client',
    placeholder: 'My research agent',
    preset:      'read_only',
  },
]

export function useBridgeFlow() {
  const connections = useConnectionsStore()
  const form = useTokenForm()

  const client = ref<BridgeClient | null>(null)
  const saving = ref<boolean>(false)
  const error = ref<string | null>(null)

  /**
   * Choose the client and fill the form for it.
   */
  function choose(next: BridgeClient): void {
    const choice = CLIENTS.find((item) => item.key === next)!

    client.value = next
    error.value = null
    form.reset(connections.model, null, choice.preset, choice.name)
  }

  /**
   * Edit an existing token.
   */
  function edit(token: TokenRead): void {
    client.value = null
    error.value = null
    form.reset(connections.model, token)
  }

  /**
   * Back to the client choice.
   */
  function clear(): void {
    client.value = null
    error.value = null
  }

  /**
   * Create the token (the issued plaintext), or save the edited one
   * (null). Failures keep the error and return undefined.
   */
  async function submit(): Promise<TokenIssued | null | undefined> {
    if (form.problem.value || saving.value) {
      return undefined
    }

    saving.value = true
    error.value = null

    try {
      if (form.original.value) {
        await connections.update(form.original.value.id, form.updatePayload())

        return null
      }

      return await connections.create(form.createPayload())
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : 'Could not save the connection'

      return undefined
    } finally {
      saving.value = false
    }
  }

  return { form, client, saving, error, choose, edit, clear, submit }
}

export type BridgeFlow = ReturnType<typeof useBridgeFlow>

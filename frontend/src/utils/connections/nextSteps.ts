/**
 * What the AI & Agents overview asks the user to do next, from the real
 * state: the three set-up steps (the MCP server on, a model provider, an
 * external agent), each marked done or not, then anything that needs
 * attention now (approvals waiting, a provider whose last test failed, a
 * Bridge token nobody connected with yet). Pure, so the order and
 * wording are tested.
 */

import type { TokenRead } from '@/api/connectionsTypes'
import type { Provider } from '@/api/providerTypes'

export type StepAction = 'mcp' | 'standard' | 'bridge' | 'approvals' | 'test' | 'connections'

export interface NextStep {
  key:      string
  title:    string
  text:     string
  done:     boolean
  action:   StepAction
  label:    string
  targetId?: number
}

export interface OverviewState {
  mcpOn:        boolean
  providers:    Provider[]
  tokens:       TokenRead[]
  bridgeOnline: number
  approvals:    number
  waiting:      TokenRead[]
}

/**
 * The set-up steps, in order.
 */
export function setupSteps(state: OverviewState): NextStep[] {
  const live = state.tokens.filter((token) => token.status === 'active')

  return [
    {
      key:    'mcp',
      title:  state.mcpOn ? 'MCP server is on' : 'Turn the MCP server on',
      text:   state.mcpOn ? 'External agents with a token can reach Phantom over MCP and the Bridge. Turn it off to cut every agent at once.' : 'While it is off every external agent is refused and its open streams are closed.',
      done:   state.mcpOn,
      action: 'mcp',
      label:  state.mcpOn ? 'Turn off' : 'Turn on',
    },
    {
      key:    'standard',
      title:  state.providers.length ? `${state.providers.length} model ${state.providers.length === 1 ? 'provider' : 'providers'} ready` : 'Add a model to chat with',
      text:   'Standard AI: Phantom calls a model (OpenAI, Anthropic, DeepSeek, Gemini, any OpenAI-compatible endpoint, Ollama or LM Studio) from the Agent page.',
      done:   state.providers.some((provider) => provider.enabled),
      action: 'standard',
      label:  state.providers.length ? 'Add another' : 'Add Standard AI',
    },
    {
      key:    'bridge',
      title:  state.bridgeOnline ? `${state.bridgeOnline} external ${state.bridgeOnline === 1 ? 'agent' : 'agents'} connected` : live.length ? 'No external agent connected right now' : 'Connect an external agent',
      text:   'Bridge: Claude Code, Codex or any MCP client connects to Phantom with a token and works with its tools.',
      done:   live.length > 0,
      action: 'bridge',
      label:  live.length ? 'Add another' : 'Connect Claude Code',
    },
  ]
}

/**
 * What needs attention now, most urgent first.
 */
export function attentionSteps(state: OverviewState): NextStep[] {
  const steps: NextStep[] = []

  if (state.approvals > 0) {
    steps.push({
      key:    'approvals',
      title:  `${state.approvals} ${state.approvals === 1 ? 'call waits' : 'calls wait'} for your approval`,
      text:   'An agent asked to do something beyond reading. Approve or deny it in the conversation.',
      done:   false,
      action: 'approvals',
      label:  'Open Agent',
    })
  }

  for (const provider of state.providers.filter((item) => item.enabled && item.last_test.ok === false)) {
    steps.push({
      key:      `test:${provider.id}`,
      title:    `${provider.display_name} failed its last test`,
      text:     provider.last_test.message ?? 'Check the key and the address, then test again.',
      done:     false,
      action:   'test',
      label:    'Test again',
      targetId: provider.id,
    })
  }

  for (const token of state.waiting) {
    steps.push({
      key:    `waiting:${token.id}`,
      title:  `${token.name} has not connected yet`,
      text:   'Run the commands shown when it was created. Lost them? Rotate the token from its row to get new ones.',
      done:   false,
      action: 'connections',
      label:  'Show connections',
    })
  }

  return steps
}

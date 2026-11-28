/**
 * What the AI & Agents overview asks the user to do next, from the real
 * state: the three set-up steps (the MCP server on, a model provider
 * enabled, an external agent connected), each done only when the state
 * says so, then anything that needs attention now (approvals waiting, a
 * provider whose last test failed, a Bridge token nobody connected with
 * yet). An open step offers the action that completes it; a done step
 * offers a quiet follow-up. Pure, so the order and wording are tested.
 */

import type { TokenRead } from '@/api/connectionsTypes'
import type { Provider } from '@/api/providerTypes'

export type StepAction = 'mcp' | 'standard' | 'bridge' | 'approvals' | 'test' | 'connections'

export interface NextStep {
  key:       string
  title:     string
  text:      string
  done:      boolean
  action:    StepAction
  label:     string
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
 * A count with its noun, singular or plural.
 */
function count(value: number, one: string, many: string): string {
  return `${value} ${value === 1 ? one : many}`
}

/**
 * The MCP server step: done while it is on.
 */
function mcpStep(state: OverviewState): NextStep {
  return {
    key:    'mcp',
    title:  state.mcpOn ? 'MCP server is on' : 'Turn the MCP server on',
    text:   state.mcpOn ? 'Agents with a token can reach Phantom. Turn it off to cut every agent at once.' : 'While it is off every external agent is refused and its open streams are closed.',
    done:   state.mcpOn,
    action: 'mcp',
    label:  state.mcpOn ? 'Turn off' : 'Turn on',
  }
}

/**
 * The Standard AI step: done once a provider is enabled. Providers that
 * are all disabled leave it open and point at the list to enable one.
 */
function standardStep(state: OverviewState): NextStep {
  const enabled = state.providers.filter((provider) => provider.enabled).length

  if (enabled) {
    return {
      key:    'standard',
      title:  `${count(enabled, 'model provider', 'model providers')} ready`,
      text:   'Chat with them from the Agent page. Add OpenAI, Anthropic, DeepSeek, Gemini, Ollama or any compatible endpoint.',
      done:   true,
      action: 'standard',
      label:  'Add another',
    }
  }

  if (state.providers.length) {
    return {
      key:    'standard',
      title:  'Enable a model provider',
      text:   `${count(state.providers.length, 'provider is', 'providers are')} set up but disabled. Enable one to chat from the Agent page.`,
      done:   false,
      action: 'connections',
      label:  'Show connections',
    }
  }

  return {
    key:    'standard',
    title:  'Add a model to chat with',
    text:   'Standard AI: Phantom calls OpenAI, Anthropic, DeepSeek, Gemini, Ollama, LM Studio or any compatible endpoint.',
    done:   false,
    action: 'standard',
    label:  'Add model',
  }
}

/**
 * The Bridge step: done only while an external agent is connected. A
 * token without a connected agent leaves it open.
 */
function bridgeStep(state: OverviewState): NextStep {
  const live = state.tokens.filter((token) => token.status === 'active').length

  if (state.bridgeOnline) {
    return {
      key:    'bridge',
      title:  `${count(state.bridgeOnline, 'external agent', 'external agents')} connected`,
      text:   'Claude Code, Codex or any MCP client works with Phantom through its token and grants.',
      done:   true,
      action: 'bridge',
      label:  'Add another',
    }
  }

  return {
    key:    'bridge',
    title:  'Connect an external agent',
    text:   live ? `No agent is connected right now. Start the client that holds ${live === 1 ? 'your token' : `one of your ${live} tokens`}, or connect a new one.` : 'Bridge: Claude Code, Codex or any MCP client connects with a token and works with Phantom.',
    done:   false,
    action: 'bridge',
    label:  'Connect',
  }
}

/**
 * The set-up steps, in order.
 */
export function setupSteps(state: OverviewState): NextStep[] {
  return [mcpStep(state), standardStep(state), bridgeStep(state)]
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
      label:  'Review',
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

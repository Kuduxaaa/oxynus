/**
 * What the AI & Agents overview asks the user to do next, from the real
 * state: the three set-up steps (the MCP server on, a model provider
 * enabled, an external agent connected), each done only when the state
 * says so, then anything that needs attention now (approvals waiting, a
 * provider whose last test failed, a Bridge token nobody connected with
 * yet). An open step offers the action that completes it; a done step
 * offers a quiet follow-up. Pure, so the order and wording are tested;
 * the wording follows the interface language.
 */

import type { TokenRead } from '@/api/connectionsTypes'
import type { Provider } from '@/api/providerTypes'
import { t, tn } from '@/i18n'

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
 * The MCP server step: done while it is on.
 */
function mcpStep(state: OverviewState): NextStep {
  return {
    key:    'mcp',
    title:  state.mcpOn ? t('connections.overview.steps.mcpOn') : t('connections.overview.steps.mcpOff'),
    text:   state.mcpOn ? t('connections.overview.steps.mcpOnText') : t('connections.overview.steps.mcpOffText'),
    done:   state.mcpOn,
    action: 'mcp',
    label:  state.mcpOn ? t('connections.overview.steps.turnOff') : t('connections.overview.steps.turnOn'),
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
      title:  tn('connections.overview.steps.providersReady', enabled),
      text:   t('connections.overview.steps.providersText'),
      done:   true,
      action: 'standard',
      label:  t('connections.overview.steps.addAnother'),
    }
  }

  if (state.providers.length) {
    return {
      key:    'standard',
      title:  t('connections.overview.steps.enableProvider'),
      text:   tn('connections.overview.steps.enableText', state.providers.length),
      done:   false,
      action: 'connections',
      label:  t('connections.overview.steps.showConnections'),
    }
  }

  return {
    key:    'standard',
    title:  t('connections.overview.steps.addModelTitle'),
    text:   t('connections.overview.steps.addModelText'),
    done:   false,
    action: 'standard',
    label:  t('connections.overview.steps.addModel'),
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
      title:  tn('connections.overview.steps.agentsOnline', state.bridgeOnline),
      text:   t('connections.overview.steps.agentsText'),
      done:   true,
      action: 'bridge',
      label:  t('connections.overview.steps.addAnother'),
    }
  }

  return {
    key:    'bridge',
    title:  t('connections.overview.steps.connectTitle'),
    text:   live ? (live === 1 ? t('connections.overview.steps.waitingOne') : tn('connections.overview.steps.waitingMany', live)) : t('connections.overview.steps.bridgeText'),
    done:   false,
    action: 'bridge',
    label:  t('connections.overview.steps.connect'),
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
      title:  tn('connections.overview.steps.approvals', state.approvals),
      text:   t('connections.overview.steps.approvalsText'),
      done:   false,
      action: 'approvals',
      label:  t('connections.overview.steps.review'),
    })
  }

  for (const provider of state.providers.filter((item) => item.enabled && item.last_test.ok === false)) {
    steps.push({
      key:      `test:${provider.id}`,
      title:    t('connections.overview.steps.testFailed', { name: provider.display_name }),
      text:     provider.last_test.message ?? t('connections.overview.steps.testFailedText'),
      done:     false,
      action:   'test',
      label:    t('connections.overview.steps.testAgain'),
      targetId: provider.id,
    })
  }

  for (const token of state.waiting) {
    steps.push({
      key:    `waiting:${token.id}`,
      title:  t('connections.overview.steps.notConnected', { name: token.name }),
      text:   t('connections.overview.steps.notConnectedText'),
      done:   false,
      action: 'connections',
      label:  t('connections.overview.steps.showConnections'),
    })
  }

  return steps
}

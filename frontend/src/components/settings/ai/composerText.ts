/**
 * Title and description of the AI composer for each step.
 */

import type { AiSheet, BridgeClient } from '@/composables/useAiComposer'
import { CLIENTS } from '@/composables/useBridgeFlow'

export interface SheetText {
  title:       string
  description: string
}

/**
 * The words for the sheet's current step.
 */
export function sheetText(sheet: AiSheet | null, kind: 'choose' | 'standard' | 'bridge', preset: string | null, client: BridgeClient | null): SheetText {
  if (!sheet) {
    return { title: 'Add connection', description: '' }
  }

  if (sheet.mode === 'issued') {
    return {
      title:       sheet.rotated ? `New token for ${sheet.issued.token.name}` : `${sheet.issued.token.name} is ready`,
      description: 'Copy the token now: it is shown only once. Then follow the steps.',
    }
  }

  if (sheet.mode === 'provider') {
    return { title: `Edit ${sheet.provider.display_name}`, description: 'Standard AI · changes apply to the next call.' }
  }

  if (sheet.mode === 'token') {
    return { title: `Edit ${sheet.token.name}`, description: 'Bridge · changes apply to its next request and close its open streams.' }
  }

  if (kind === 'standard') {
    return {
      title:       preset ? `Add ${preset}` : 'Add Standard AI',
      description: preset ? 'Phantom calls this model itself. Nothing is sent until you start a conversation and confirm what it shares.' : 'Pick the model provider. Cloud providers need an API key; local ones run on this machine or your network.',
    }
  }

  if (kind === 'bridge') {
    const choice = CLIENTS.find((item) => item.key === client)

    return {
      title:       choice ? `Connect ${choice.title}` : 'Add a Bridge connection',
      description: choice ? 'Name it, choose what it may do, then copy the token and run the steps shown.' : 'An agent you run elsewhere connects to Phantom with its own token.',
    }
  }

  return { title: 'Add connection', description: 'Pick the kind of AI to bring into Phantom.' }
}

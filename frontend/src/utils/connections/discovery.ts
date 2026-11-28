/**
 * When the provider form may list the provider's models on its own,
 * and with what: a full base URL (https for a remote provider, the host
 * and port confirmed for a local one) and the key when the provider
 * needs one. Editing, a stored key is used by the backend only while the
 * base URL is unchanged. Pure, so the rule is tested.
 */

import type { DraftDiscover, ModelInfo, Provider } from '@/api/providerTypes'
import { endpointOf, type ProviderDraft } from './providers'

export interface DiscoveryInput {
  draft:       ProviderDraft
  confirmed:   boolean
  needsSecret: boolean
  original:    Provider | null
}

/**
 * The discovery request, or null while the form is not complete enough.
 */
export function discoveryBody({ draft, confirmed, needsSecret, original }: DiscoveryInput): DraftDiscover | null {
  const endpoint = endpointOf(draft.baseUrl)
  const secret = draft.secret.trim()

  if (!endpoint || (draft.mode === 'remote' && endpoint.scheme !== 'https')) {
    return null
  }

  if (draft.mode === 'local' && !confirmed) {
    return null
  }

  const storedKey = original !== null && original.has_secret && original.base_url === draft.baseUrl.trim().replace(/\/$/, '')

  if (needsSecret && !secret && !storedKey) {
    return null
  }

  return {
    kind:            draft.kind,
    base_url:        draft.baseUrl.trim(),
    mode:            draft.mode,
    local_confirmed: draft.mode === 'local' && confirmed,
    ...(secret ? { secret } : {}),
    ...(original ? { provider_id: original.id } : {}),
  }
}

/**
 * The model to preselect: the one already chosen when the provider
 * still offers it, else the first chat model listed (embedding, speech
 * and image models are skipped when anything else is offered).
 */
export function preferredModel(models: ModelInfo[], current: string): string {
  if (current && models.some((model) => model.id === current)) {
    return current
  }

  const chat = models.find((model) => !/embed|whisper|tts|dall-e|moderation|image|audio/i.test(model.id))

  return (chat ?? models[0])?.id ?? current
}

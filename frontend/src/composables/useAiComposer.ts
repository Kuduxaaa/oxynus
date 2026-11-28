/**
 * The one composer of Settings → AI & Agents, shared by its tabs: add a
 * connection (starting at the type choice, or straight at Standard AI or
 * Bridge), edit a provider or a Bridge token, or show a token just
 * issued or rotated. The module provides it; rows and buttons anywhere
 * below inject it, so every flow opens the same docked sheet.
 *
 * A token's plaintext lives here only while the sheet shows it; closing
 * the sheet drops it.
 */

import { type InjectionKey, inject, provide, ref } from 'vue'
import type { TokenIssued, TokenRead } from '@/api/connectionsTypes'
import type { Provider } from '@/api/providerTypes'
import type { AddStart } from '@/utils/settingsSections'

export type BridgeClient = 'claude_code' | 'codex' | 'mcp' | 'custom'

export type AiSheet =
  | { mode: 'add'; start: AddStart }
  | { mode: 'provider'; provider: Provider }
  | { mode: 'token'; token: TokenRead }
  | { mode: 'issued'; issued: TokenIssued; rotated: boolean; client: BridgeClient }

/**
 * Create the composer state.
 */
export function createAiComposer() {
  const sheet = ref<AiSheet | null>(null)

  const add = (start: AddStart = 'choose') => { sheet.value = { mode: 'add', start } }
  const editProvider = (provider: Provider) => { sheet.value = { mode: 'provider', provider } }
  const editToken = (token: TokenRead) => { sheet.value = { mode: 'token', token } }
  const issued = (value: TokenIssued, client: BridgeClient, rotated = false) => { sheet.value = { mode: 'issued', issued: value, rotated, client } }
  const close = () => { sheet.value = null }

  return { sheet, add, editProvider, editToken, issued, close }
}

export type AiComposer = ReturnType<typeof createAiComposer>

const KEY: InjectionKey<AiComposer> = Symbol('ai-composer')

/**
 * Create the composer and make it available to the module's children.
 */
export function provideAiComposer(): AiComposer {
  const composer = createAiComposer()

  provide(KEY, composer)

  return composer
}

/**
 * The module's composer.
 *
 * Throws when used outside the AI & Agents module.
 */
export function useAiComposer(): AiComposer {
  const composer = inject(KEY, null)

  if (!composer) {
    throw new Error('useAiComposer() needs the AI & Agents module')
  }

  return composer
}

/**
 * State of the token composer: name, description, vaults, grants and
 * expiry, filled from a preset or an existing token, and the request
 * body it produces. Holds no secret: the issued plaintext lives only in
 * the composer's result view.
 */

import { computed, ref } from 'vue'
import type { Grants, PermissionModel, TokenCreate, TokenRead } from '@/api/connectionsTypes'
import { normalize } from '@/utils/connections/grants'
import { type ExpiryChoice, expiryFor } from '@/utils/connections/expiry'

export function useTokenForm() {
  const name = ref<string>('')
  const description = ref<string>('')
  const allVaults = ref<boolean>(false)
  const vaultIds = ref<number[]>([])
  const grants = ref<Grants>({})
  const expiry = ref<ExpiryChoice>('90')
  const customDate = ref<string>('')
  const keepExpiry = ref<boolean>(false)
  const original = ref<TokenRead | null>(null)

  /**
   * The chosen expiry: an ISO time, null for never, undefined while a
   * custom date is missing or in the past.
   */
  const expiresAt = computed<string | null | undefined>(() => (keepExpiry.value ? original.value?.expires_at ?? null : expiryFor(expiry.value, customDate.value)))

  const problem = computed<string | null>(() => {
    if (!name.value.trim()) {
      return 'Name the token so you recognise it later'
    }

    if (!allVaults.value && !vaultIds.value.length) {
      return 'Choose at least one vault, or all vaults'
    }

    if (expiresAt.value === undefined) {
      return 'Choose a future expiry date'
    }

    return null
  })

  /**
   * Start a new token from the default preset, or edit an existing one.
   */
  function reset(model: PermissionModel | null, token: TokenRead | null = null, activeVault: number | null = null): void {
    original.value = token
    name.value = token?.name ?? ''
    description.value = token?.description ?? ''
    allVaults.value = token?.all_vaults ?? false
    vaultIds.value = token ? [...token.vault_ids] : activeVault !== null ? [activeVault] : []
    grants.value = token ? normalize(token.grants) : normalize(model?.presets.find((item) => item.key === model.default_preset)?.grants ?? {})
    expiry.value = token ? (token.expires_at ? 'custom' : 'never') : '90'
    customDate.value = token?.expires_at ? token.expires_at.slice(0, 10) : ''
    keepExpiry.value = token !== null
  }

  /**
   * Switch a vault on or off.
   */
  function toggleVault(id: number): void {
    vaultIds.value = vaultIds.value.includes(id) ? vaultIds.value.filter((item) => item !== id) : [...vaultIds.value, id]
  }

  /**
   * The request body.
   */
  function payload(): TokenCreate {
    return {
      name:        name.value.trim(),
      description: description.value.trim() || null,
      grants:      normalize(grants.value),
      all_vaults:  allVaults.value,
      vault_ids:   allVaults.value ? [] : [...vaultIds.value].sort((left, right) => left - right),
      expires_at:  expiresAt.value ?? null,
    }
  }

  return { name, description, allVaults, vaultIds, grants, expiry, customDate, keepExpiry, original, expiresAt, problem, reset, toggleVault, payload }
}

export type TokenForm = ReturnType<typeof useTokenForm>

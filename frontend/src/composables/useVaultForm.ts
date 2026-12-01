/**
 * The New vault form, shared by the New vault composer and the first
 * vault step of the onboarding: name, platform, target domain, an
 * optional colour or photo for the vault column, and an optional
 * program URL and scope rules (one pattern per line). `submit`
 * creates the vault through the vaults store, which makes it the active
 * vault; exclusions given without inclusions are added afterwards, so
 * the default scope of the target domain is kept.
 */

import { computed, ref } from 'vue'
import type { Platform } from '@/api/types'
import type { Vault } from '@/types'
import { t } from '@/i18n'
import { useVaultsStore } from '@/stores/vaults'
import { toVault } from '@/api/adapters'
import { vaultsApi } from '@/api/resources'

/**
 * Split a textarea into one pattern per non-empty line.
 */
function lines(value: string): string[] {
  return value
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
}

export function useVaultForm() {
  const vaults = useVaultsStore()

  const name = ref<string>('')
  const platform = ref<Platform>('hackerone')
  const targetDomain = ref<string>('')
  const programUrl = ref<string>('')
  const scopeIn = ref<string>('')
  const scopeOut = ref<string>('')
  const avatarColor = ref<string | null>(null)
  const avatarPicture = ref<string | null>(null)
  const submitting = ref<boolean>(false)
  const error = ref<string | null>(null)

  const valid = computed<boolean>(() => name.value.trim() !== '' && targetDomain.value.trim() !== '')
  const canSubmit = computed<boolean>(() => valid.value && !submitting.value)

  const touched = computed<boolean>(() =>
    [name, targetDomain, programUrl, scopeIn, scopeOut].some((field) => field.value.trim() !== ''),
  )

  /**
   * Empty every field.
   */
  function reset(): void {
    name.value = ''
    platform.value = 'hackerone'
    targetDomain.value = ''
    programUrl.value = ''
    scopeIn.value = ''
    scopeOut.value = ''
    avatarColor.value = null
    avatarPicture.value = null
    error.value = null
  }

  /**
   * Create the vault; on failure keep the message and return null.
   */
  async function submit(): Promise<Vault | null> {
    if (!canSubmit.value) {
      return null
    }

    submitting.value = true
    error.value = null

    const rulesIn = lines(scopeIn.value)
    const rulesOut = lines(scopeOut.value)

    try {
      let vault = await vaults.create({
        name:          name.value.trim(),
        platform:      platform.value,
        target_domain: targetDomain.value.trim(),
        program_url:   programUrl.value.trim() || null,
        scope_rules:   rulesIn.length ? { in: rulesIn, out: rulesOut } : undefined,
        avatar_color:  avatarColor.value ?? undefined,
      })

      if (avatarPicture.value) {
        vault = toVault(await vaultsApi.setAvatar(vault.id, avatarPicture.value))
        vaults.upsert(vault)
      }

      if (!rulesIn.length && rulesOut.length) {
        vault = await vaults.update(vault.id, { scope_rules: { in: vault.scope_rules.in, out: rulesOut } })
      }

      return vault
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : t('shell.newVault.failed')

      return null
    } finally {
      submitting.value = false
    }
  }

  return { name, platform, targetDomain, programUrl, scopeIn, scopeOut, avatarColor, avatarPicture, submitting, error, valid, canSubmit, touched, reset, submit }
}

export type VaultForm = ReturnType<typeof useVaultForm>

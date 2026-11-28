/**
 * Adding or editing a model provider (Standard AI) in the AI composer:
 * the form, then saving it. A new provider is created with read-only
 * grants, then the grants and "allowed without asking" chosen in the
 * form are applied; editing saves the settings, a newly typed credential
 * and the grants in one go. The typed credential lives in the form only
 * until it is sent.
 */

import { ref } from 'vue'
import type { Provider, ProviderPreset } from '@/api/providerTypes'
import { t } from '@/i18n'
import { useConnectionsStore } from '@/stores/connections'
import { useProvidersStore } from '@/stores/providers'
import { sameGrants } from '@/utils/connections/grants'
import { useProviderForm } from './useProviderForm'

export function useProviderFlow() {
  const providers = useProvidersStore()
  const connections = useConnectionsStore()
  const form = useProviderForm()

  const saving = ref<boolean>(false)
  const error = ref<string | null>(null)

  /**
   * Start a new provider from a preset with read-only grants.
   */
  function pick(preset: ProviderPreset): void {
    const readOnly = connections.model?.presets.find((item) => item.key === connections.model?.default_preset)

    error.value = null
    form.start(preset, { ...(readOnly?.grants ?? {}) })
  }

  /**
   * Edit an existing provider.
   */
  function edit(provider: Provider): void {
    error.value = null
    form.edit(provider, providers.catalog?.presets ?? [])
  }

  /**
   * Forget the draft.
   */
  function clear(): void {
    error.value = null
    form.clear()
  }

  /**
   * Save; the saved provider, or null when it failed (the error is kept).
   */
  async function submit(): Promise<Provider | null> {
    if (form.problem.value || saving.value) {
      return null
    }

    saving.value = true
    error.value = null

    try {
      const original = form.original.value
      let saved = original ? await providers.update(original.id, form.settings()) : await providers.create(form.createPayload())
      const secret = form.draft.value!.secret.trim()

      if (original && secret) {
        saved = await providers.setSecret(saved.id, secret)
      }

      if (!sameGrants(saved.grants, form.grants.value) || [...saved.auto_approve].sort().join() !== [...form.autoApprove.value].sort().join()) {
        saved = await providers.setGrants(saved.id, { grants: form.grants.value, auto_approve: form.autoApprove.value })
      }

      form.draft.value!.secret = ''

      return saved
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : t('ai.flow.providerFailed')

      return null
    } finally {
      saving.value = false
    }
  }

  /**
   * Remove the stored credential of the provider being edited.
   */
  async function clearSecret(): Promise<void> {
    const original = form.original.value

    if (original) {
      form.edit(await providers.clearSecret(original.id), providers.catalog?.presets ?? [])
    }
  }

  return { form, saving, error, pick, edit, clear, submit, clearSecret }
}

export type ProviderFlow = ReturnType<typeof useProviderFlow>

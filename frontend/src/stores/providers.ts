/**
 * Configured model providers, their presets, discovered models and the
 * usage summary, for Settings → AI providers and the agent composer's
 * model picker. `ai.provider.updated` keeps the list current.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { providersApi } from '@/api/resources'
import { realtime } from '@/api/realtime'
import { t } from '@/i18n'
import type { ModelInfo, Provider, ProviderCatalog, ProviderCreate, ProviderGrantsUpdate, ProviderSettings, TestResult, UsageSummary } from '@/api/providerTypes'

export const useProvidersStore = defineStore('providers', () => {
  const items = ref<Provider[]>([])
  const catalog = ref<ProviderCatalog | null>(null)
  const usage = ref<UsageSummary | null>(null)
  const models = ref<Record<number, ModelInfo[]>>({})
  const tests = ref<Record<number, TestResult>>({})
  const loaded = ref<boolean>(false)
  const error = ref<string | null>(null)

  /**
   * Read the providers and the presets.
   */
  async function load(): Promise<void> {
    try {
      const [next, presets] = await Promise.all([providersApi.list(), catalog.value ? Promise.resolve(catalog.value) : providersApi.catalog()])

      items.value = next
      catalog.value = presets
      error.value = null
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : t('connections.providers.loadFailed')
    } finally {
      loaded.value = true
    }
  }

  function upsert(provider: Provider): Provider {
    items.value = items.value.some((item) => item.id === provider.id)
      ? items.value.map((item) => (item.id === provider.id ? provider : item))
      : [...items.value, provider]

    return provider
  }

  const byId = (id: number | null | undefined) => items.value.find((item) => item.id === id)

  const create = async (input: ProviderCreate) => upsert(await providersApi.create(input))
  const update = async (id: number, input: ProviderSettings) => upsert(await providersApi.update(id, input))
  const setSecret = async (id: number, value: string) => upsert(await providersApi.setSecret(id, value))
  const clearSecret = async (id: number) => upsert(await providersApi.clearSecret(id))
  const setGrants = async (id: number, input: ProviderGrantsUpdate) => upsert(await providersApi.grants(id, input))

  /**
   * Remove a provider.
   */
  async function remove(id: number): Promise<void> {
    await providersApi.remove(id)
    items.value = items.value.filter((item) => item.id !== id)
  }

  /**
   * Test the connection; the result is kept for the row.
   */
  async function test(id: number): Promise<TestResult> {
    const result = await providersApi.test(id)

    tests.value = { ...tests.value, [id]: result }

    if (result.ok) {
      models.value = { ...models.value, [id]: result.models }
    }

    void refresh(id)

    return result
  }

  /**
   * Discover the provider's models (cached).
   */
  async function discover(id: number, force = false): Promise<ModelInfo[]> {
    if (!force && models.value[id]) {
      return models.value[id]!
    }

    const found = await providersApi.models(id)

    models.value = { ...models.value, [id]: found }

    return found
  }

  /**
   * Re-read one provider.
   */
  async function refresh(id: number): Promise<void> {
    try {
      upsert(await providersApi.get(id))
    } catch {
      items.value = items.value.filter((item) => item.id !== id)
    }
  }

  /**
   * Read the usage summary.
   */
  async function loadUsage(days = 30): Promise<void> {
    usage.value = await providersApi.usage(days)
  }

  realtime.on('ai.provider.updated', (message) => {
    const id = Number(message.data?.id)

    if (loaded.value && Number.isInteger(id)) {
      void (message.data?.action === 'deleted' ? load() : refresh(id))
    }
  })

  return { items, catalog, usage, models, tests, loaded, error, load, byId, create, update, remove, setSecret, clearSecret, setGrants, test, discover, refresh, loadUsage }
})

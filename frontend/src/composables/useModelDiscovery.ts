/**
 * Lists a provider's models while its form is being filled: as soon as
 * the base URL and key (or the confirmed local host and port) are valid,
 * and again whenever they change (debounced), the backend asks the
 * provider. For a new provider the first chat model is preselected
 * unless the chosen one is offered; an edited provider keeps its model.
 * A model can always be typed by hand.
 */

import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { ModelInfo } from '@/api/providerTypes'
import { providersApi } from '@/api/resources'
import { discoveryBody, preferredModel } from '@/utils/connections/discovery'
import { failureText } from '@/utils/connections/providers'
import type { ProviderForm } from './useProviderForm'

const DELAY_MS = 600

export function useModelDiscovery(form: ProviderForm) {
  const models = ref<ModelInfo[]>([])
  const state = ref<'waiting' | 'listing' | 'ok' | 'failed'>('waiting')
  const message = ref<string>('')

  let timer: ReturnType<typeof setTimeout> | null = null
  let sequence = 0

  const body = computed(() => (form.draft.value
    ? discoveryBody({
        draft:       form.draft.value,
        confirmed:   form.confirmed.value || !form.needsConfirm.value,
        needsSecret: Boolean(form.preset.value?.needs_secret),
        original:    form.original.value,
      })
    : null))

  /**
   * Ask the provider now.
   */
  async function run(): Promise<void> {
    const request = body.value
    const mine = ++sequence

    if (!request) {
      state.value = 'waiting'

      return
    }

    state.value = 'listing'

    try {
      const result = await providersApi.discover(request)

      if (mine !== sequence) {
        return
      }

      if (!result.ok) {
        state.value = 'failed'
        message.value = result.message ?? failureText(result.code)

        return
      }

      models.value = result.models
      state.value = 'ok'
      message.value = `${result.model_count} ${result.model_count === 1 ? 'model' : 'models'} found (${result.latency_ms} ms)`

      const draft = form.draft.value

      if (draft && !(form.original.value && draft.model.trim())) {
        draft.model = preferredModel(result.models, draft.model.trim())
      }
    } catch (failure) {
      if (mine === sequence) {
        state.value = 'failed'
        message.value = failure instanceof Error ? failure.message : 'Could not list the models'
      }
    }
  }

  watch(() => JSON.stringify(body.value), () => {
    if (timer) {
      clearTimeout(timer)
    }

    timer = setTimeout(() => void run(), DELAY_MS)
  }, { immediate: true })

  onBeforeUnmount(() => {
    sequence++

    if (timer) {
      clearTimeout(timer)
    }
  })

  return { models, state, message, run }
}

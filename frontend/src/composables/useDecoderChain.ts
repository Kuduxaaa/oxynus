/**
 * Run the decoder chain whenever the input or the steps change, keeping
 * only the latest run's results, and expose the final output and the
 * suggestions for the next step.
 */

import { computed, ref, watch } from 'vue'
import { useDecoderStore } from '@/stores/decoder'
import { utf8 } from '@/utils/decoder/bytes'
import { runChain, type StepResult } from '@/utils/decoder/chain'
import { suggest, type Suggestion } from '@/utils/decoder/detect'

const DEBOUNCE_MS = 120

export function useDecoderChain() {
  const store = useDecoderStore()

  const results = ref<StepResult[]>([])
  const running = ref<boolean>(false)

  const inputBytes = computed<Uint8Array>(() => utf8(store.input))

  const last = computed<Uint8Array | null>(() => {
    if (!store.steps.length) {
      return inputBytes.value
    }

    return results.value[store.steps.length - 1]?.output ?? null
  })

  const suggestions = computed<Suggestion[]>(() => (last.value ? suggest(last.value) : []))

  let run = 0
  let timer: number | undefined

  async function execute(): Promise<void> {
    const current = ++run

    running.value = true

    const next = await runChain(inputBytes.value, store.steps)

    if (current === run) {
      results.value = next
      running.value = false
    }
  }

  watch(() => [store.input, store.steps], () => {
    window.clearTimeout(timer)
    timer = window.setTimeout(() => void execute(), DEBOUNCE_MS)
  }, { deep: true, immediate: true })

  return { results, running, last, suggestions, inputBytes }
}

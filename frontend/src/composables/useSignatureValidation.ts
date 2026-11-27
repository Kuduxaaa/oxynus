/**
 * Debounced backend validation of a signature draft. Only the latest
 * answer is kept; built-in signatures are read-only and are not
 * re-validated.
 */

import { onBeforeUnmount, ref, type ComputedRef, type Ref } from 'vue'
import type { YamlStatus } from '@/components/organisms/PYamlEditor.vue'
import { useTemplatesStore } from '@/stores/templates'
import { validMessage } from '@/utils/signatureValidation'

const VALIDATE_DELAY_MS = 400

export function useSignatureValidation(
  draft:      Ref<string>,
  isUser:     ComputedRef<boolean>,
  loadedYaml: ComputedRef<string | null>,
) {
  const templates = useTemplatesStore()

  const status = ref<YamlStatus>({ state: 'idle' })

  let validateTimer: number | undefined

  let validateSeq = 0

  onBeforeUnmount(() => window.clearTimeout(validateTimer))

  /**
   * Validate the draft with the backend after a short pause in typing.
   */
  function schedule(): void {
    window.clearTimeout(validateTimer)
    validateSeq++

    if (loadedYaml.value === null) {
      status.value = { state: 'idle', message: 'Loading…' }
      return
    }

    if (!isUser.value) {
      status.value = { state: 'idle', message: 'Built-in signature · read-only, duplicate it to make changes' }
      return
    }

    status.value = { state: 'checking' }

    const seq = validateSeq
    const source = draft.value

    validateTimer = window.setTimeout(async () => {
      try {
        const report = await templates.validate(source)

        if (seq !== validateSeq) {
          return
        }

        status.value = report.valid
          ? { state: 'valid', message: validMessage(report.metadata) }
          : { state: 'invalid', message: `${report.errors.length} ${report.errors.length === 1 ? 'error' : 'errors'}`, errors: report.errors }
      } catch (error) {
        if (seq === validateSeq) {
          status.value = { state: 'invalid', message: error instanceof Error ? error.message : 'Validation failed' }
        }
      }
    }, VALIDATE_DELAY_MS)
  }

  /**
   * Show errors the backend returned for a save, discarding any pending
   * validation answer.
   */
  function reject(message: string, errors: string[]): void {
    validateSeq++
    status.value = { state: 'invalid', message, errors }
  }

  return { status, schedule, reject }
}

/**
 * The visual builder's view of the signature draft.
 *
 * The YAML draft stays the single source of truth: the builder reads it
 * into a document tree, edits the tree in place and writes it back to the
 * draft, so Source and Builder always show the same signature and the
 * unsaved-changes state covers both. Edits typed in Source are read back
 * into the builder.
 *
 * A source with comments can still be shown, but builder edits would
 * remove the comments, so editing waits for an explicit "edit anyway".
 */

import { computed, ref, watch, type Ref } from 'vue'
import { analyseSignature, type DocMap, type SignatureAnalysis } from '@/utils/signatureDoc'
import { emitYaml } from '@/utils/yamlEmit'

export function useSignatureBuilder(draft: Ref<string>, editable: Ref<boolean>) {
  const analysis = ref<SignatureAnalysis>(analyseSignature(draft.value))
  const doc = ref<DocMap | null>(analysis.value.doc)
  const acceptedComments = ref<boolean>(false)
  const request = ref<number>(0)

  let written: string | null = null

  const locked = computed<string | null>(() => analysis.value.lock)

  const readonly = computed<boolean>(() =>
    !editable.value || Boolean(locked.value) || (analysis.value.comments > 0 && !acceptedComments.value),
  )

  /**
   * Write the edited tree back into the draft.
   */
  function commit(): void {
    if (!doc.value || readonly.value) {
      return
    }

    written = emitYaml(doc.value)
    draft.value = written
  }

  function reread(source: string): void {
    analysis.value = analyseSignature(source)
    doc.value = analysis.value.doc

    const count = Array.isArray(doc.value?.requests) ? doc.value.requests.length : 0

    request.value = Math.min(request.value, Math.max(0, count - 1))
  }

  watch(draft, (source) => {
    if (source === written) {
      analysis.value = { ...analysis.value, comments: 0 }

      return
    }

    written = null
    acceptedComments.value = false
    reread(source)
  })

  watch(editable, () => {
    acceptedComments.value = false
  })

  return { analysis, doc, locked, readonly, acceptedComments, request, commit }
}

export type SignatureBuilder = ReturnType<typeof useSignatureBuilder>

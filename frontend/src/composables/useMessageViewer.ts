/**
 * The message viewer's view state on top of `useMessageContent`: which
 * lines the code view shows (highlighted pieces, or the hex dump), what
 * can fold (pretty JSON and markup), find over the shown lines, the
 * Headers / Params / Parts data, the body metadata, and the line-number
 * preference. Everything works on what is shown, so masking holds.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, ref, watch, type Ref } from 'vue'
import type { MessageSource } from '@/composables/useMessageContent'
import { useMessageContent } from '@/composables/useMessageContent'
import { useCodeLines } from '@/composables/useCodeLines'
import { useMessageFind } from '@/composables/useMessageFind'
import type { TextPiece } from '@/utils/secrets'
import type { BodyLanguage } from '@/utils/syntaxTokens'
import { bodyMeta } from '@/utils/viewer/bodyMeta'
import { headerRows, paramRows, type FieldRow } from '@/utils/viewer/fields'
import { boundaryOf, parseMultipart, type MultipartPart } from '@/utils/viewer/multipart'

export function useMessageViewer(source: MessageSource, model: Ref<string>) {
  const content = useMessageContent(source, model)

  const numbers = useLocalStorage<boolean>('phantom.viewer.lines', true)
  const dimensions = ref<string | null>(null)

  watch(() => source.body, () => {
    dimensions.value = null
  })

  const codeMode = computed<boolean>(() => ['pretty', 'raw', 'hex'].includes(content.mode.value) || content.locked.value)

  const pieces = computed<TextPiece[] | null>(() => (content.mode.value === 'hex' && !content.locked.value ? null : content.shown.value))
  const hexText = computed<string>(() => content.hex.value)

  const foldLanguage = computed<BodyLanguage | null>(() => {
    const language = content.language.value

    return content.mode.value === 'pretty' && (language === 'json' || language === 'markup') ? language : null
  })

  const code = useCodeLines(pieces, hexText, foldLanguage)
  const find = useMessageFind(code.lines)

  const fields = computed<FieldRow[]>(() => {
    if (content.mode.value === 'headers') {
      return headerRows(source.head, content.reveal.value)
    }

    if (content.mode.value === 'params') {
      return paramRows(source.head, content.bodyText.value, content.contentType.value, content.reveal.value)
    }

    return []
  })

  const parts = computed<MultipartPart[]>(() => {
    const boundary = content.mode.value === 'multipart' ? boundaryOf(content.contentType.value) : null

    return boundary ? parseMultipart(content.bodyText.value, boundary, content.reveal.value) : []
  })

  const meta = computed(() => bodyMeta(source.body, content.contentType.value, content.bytes.value.length))

  /**
   * Open find for the code view (Ctrl+F inside the viewer).
   */
  function openFind(): void {
    if (codeMode.value && !source.editable) {
      find.open.value = true
    }
  }

  return { ...content, numbers, dimensions, codeMode, code, find, fields, parts, meta, openFind }
}

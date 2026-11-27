<script setup lang="ts">
/**
 * The one HTTP message viewer and editor used across Phantom: proxy
 * history, repeater, findings evidence, comparer.
 *
 * Modes:
 *   Pretty  — the body formatted for its language (JSON, HTML/XML, form).
 *   Raw     — the message as on the wire, highlighted. With `editable` it
 *             becomes the editor: a transparent textarea over the
 *             highlighted text, bound with `v-model`.
 *   Hex     — offset / hex / ASCII dump of the body bytes.
 *   Preview — images, and HTML rendered in a sandbox with scripts off.
 *
 * Modes that make no sense for a message (Pretty for plain text, Preview
 * for JSON) are not offered. `marks` highlights every occurrence of the
 * given strings (a payload, a matched value). The chosen mode and line
 * wrapping are remembered as interface preferences.
 *
 * Secrets (credential headers, cookie values, sensitive parameters and
 * JSON fields, known token formats) are masked by default in every mode;
 * the toolbar reveals them for this viewer only. Copy copies what is
 * shown. An editor with hidden secrets is read-only until revealed, so a
 * placeholder can never be sent by mistake. The bound text and captured
 * bytes are never changed.
 *
 * The derived state lives in `useMessageContent`; this component only
 * picks which part renders it. Selected text gets the shared selection
 * menu (copy, scope actions for hosts and URLs, add to payloads with
 * the flow and part as its source).
 */

import { useLocalStorage } from '@vueuse/core'
import type { MessageBody } from '@/api/types'
import { useMessageContent } from '@/composables/useMessageContent'
import PSelectionMenu from '@/components/molecules/PSelectionMenu.vue'
import PAddToPayloads from '@/components/payloads/PAddToPayloads.vue'
import type { PayloadFlowPart } from '@/api/payloadTypes'
import PMessageCode from './PMessageCode.vue'
import PMessageEditor from './PMessageEditor.vue'
import PMessageLocked from './PMessageLocked.vue'
import PMessagePreview from './PMessagePreview.vue'
import PMessageToolbar from './PMessageToolbar.vue'

interface Props {
  head?:        string
  body?:        MessageBody | null
  mime?:        string | null
  editable?:    boolean
  label?:       string
  emptyText?:   string
  marks?:       string[]
  downloadUrl?: string | null
  flowId?:      number | null
  part?:        PayloadFlowPart | null
}

const props = withDefaults(defineProps<Props>(), {
  head:        '',
  body:        null,
  mime:        null,
  editable:    false,
  label:       '',
  emptyText:   'No message',
  marks:       () => [],
  downloadUrl: null,
  flowId:      null,
  part:        null,
})

const model = defineModel<string>({ default: '' })

const wrap = useLocalStorage<boolean>('phantom.viewer.wrap', true)

const {
  contentType,
  modes,
  mode,
  tokens,
  shown,
  secrets,
  reveal,
  locked,
  previewHtml,
  hex,
  isImage,
  imageSource,
  sizeLabel,
  isEmpty,
  copy,
} = useMessageContent(props, model)
</script>

<template>
  <section class="p-message" :class="{ 'is-wrapped': wrap }">
    <PMessageToolbar
      v-model:mode="mode"
      v-model:reveal="reveal"
      v-model:wrap="wrap"
      :label="label"
      :modes="modes"
      :truncated="Boolean(body?.truncated)"
      :size-label="sizeLabel"
      :content-type="contentType"
      :secrets="secrets"
      :download-url="downloadUrl && body ? downloadUrl : null"
      @copy="copy"
    />

    <div v-if="isEmpty" class="p-message__empty">{{ emptyText }}</div>

    <PSelectionMenu v-else>
      <PMessageLocked v-if="locked" :secrets="secrets" :tokens="shown" :wrap="wrap" @reveal="reveal = true" />

      <PMessageEditor v-else-if="editable" v-model="model" :tokens="tokens" :label="label" :wrap="wrap" />

      <PMessagePreview v-else-if="mode === 'preview'" :is-image="isImage" :image-source="imageSource" :html="previewHtml" />

      <div v-else-if="mode === 'hex' && secrets && !reveal" class="p-message__empty">
        The body contains hidden secrets. Reveal them to see the raw bytes.
      </div>

      <PMessageCode v-else-if="mode === 'hex'" :text="hex" :wrap="wrap" />

      <PMessageCode v-else :tokens="shown" :wrap="wrap" />

      <template #actions="{ selection }">
        <PAddToPayloads :text="selection.text" :flow-id="flowId" :part="part" />
      </template>
    </PSelectionMenu>
  </section>
</template>

<style scoped>
.p-message {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
}

.p-message__empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12.5px;
  color: var(--fg-faint);
}
</style>

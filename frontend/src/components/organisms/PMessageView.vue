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
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, ref } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import type { MessageBody } from '@/api/types'
import { useUiStore } from '@/stores/ui'
import { maskPieces, maskText } from '@/utils/secrets'
import {
  detectLanguage,
  hexDump,
  prettyForm,
  prettyJson,
  prettyMarkup,
  tokenizeBody,
  tokenizeMessage,
  type Token,
} from '@/utils/httpSyntax'

type Mode = 'pretty' | 'raw' | 'hex' | 'preview'

interface Props {
  head?:      string
  body?:      MessageBody | null
  mime?:      string | null
  editable?:  boolean
  label?:     string
  emptyText?:   string
  marks?:       string[]
  downloadUrl?: string | null
}

const props = withDefaults(defineProps<Props>(), {
  head:      '',
  body:      null,
  mime:      null,
  editable:  false,
  label:     '',
  emptyText: 'No message',
  marks:       () => [],
  downloadUrl: null,
})

const model = defineModel<string>({ default: '' })

const ui = useUiStore()

const preferred = useLocalStorage<Mode>('phantom.viewer.mode', 'pretty')
const wrap = useLocalStorage<boolean>('phantom.viewer.wrap', true)

const highlight = ref<HTMLElement | null>(null)

const MODE_LABELS: Record<Mode, string> = {
  pretty:  'Pretty',
  raw:     'Raw',
  hex:     'Hex',
  preview: 'Preview',
}

const contentType = computed<string>(() => {
  if (props.body?.mime) {
    return props.body.mime
  }

  if (props.mime) {
    return props.mime
  }

  return props.head.match(/^content-type:\s*([^\r\n;]+)/im)?.[1]?.trim().toLowerCase() ?? ''
})

const bytes = computed<Uint8Array>(() => {
  const body = props.body

  if (!body?.content) {
    return new Uint8Array()
  }

  if (body.encoding === 'base64') {
    return Uint8Array.from(atob(body.content), (char) => char.charCodeAt(0))
  }

  return new TextEncoder().encode(body.content)
})

const isBinary = computed<boolean>(() => props.body?.encoding === 'base64')

const bodyText = computed<string>(() => (props.body && !isBinary.value ? props.body.content : ''))

const language = computed(() => detectLanguage(contentType.value, bodyText.value))

const isImage = computed<boolean>(() => contentType.value.startsWith('image/') && bytes.value.length > 0)

const isHtml = computed<boolean>(() => contentType.value.includes('html') && bodyText.value.length > 0)

const pretty = computed<string | null>(() => {
  const text = bodyText.value

  if (!text) {
    return null
  }

  if (language.value === 'json') return prettyJson(text)
  if (language.value === 'markup') return prettyMarkup(text)
  if (language.value === 'form') return prettyForm(text)

  return null
})

const modes = computed<Mode[]>(() => {
  if (props.editable) {
    return ['raw']
  }

  const list: Mode[] = []

  if (pretty.value !== null) list.push('pretty')

  list.push('raw')

  if (bytes.value.length) list.push('hex')
  if (isImage.value || isHtml.value) list.push('preview')

  return list
})

const mode = computed<Mode>({
  get: () => (modes.value.includes(preferred.value) ? preferred.value : (modes.value[0] ?? 'raw')),
  set: (value) => (preferred.value = value),
})

const rawText = computed<string>(() => {
  if (props.editable) {
    return model.value
  }

  const body = isBinary.value
    ? `[binary body · ${bytes.value.length} bytes · ${contentType.value || 'unknown type'} — see Hex or Preview]`
    : bodyText.value

  return body ? `${props.head}\n\n${body}` : props.head
})

function escapeRegex(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/**
 * Split tokens around every occurrence of the marked strings. Matches
 * that span two tokens are marked per token part.
 */
function applyMarks(list: Token[]): Token[] {
  const needles = props.marks.filter(Boolean)

  if (!needles.length) {
    return list
  }

  const pattern = new RegExp(`(${needles.map(escapeRegex).join('|')})`, 'g')
  const out: Token[] = []

  for (const token of list) {
    let last = 0

    for (const match of token.text.matchAll(pattern)) {
      const index = match.index ?? 0

      if (index > last) {
        out.push({ text: token.text.slice(last, index), cls: token.cls })
      }

      out.push({ text: match[0], cls: `${token.cls} tok-mark` })
      last = index + match[0].length
    }

    if (last < token.text.length) {
      out.push({ text: token.text.slice(last), cls: token.cls })
    }
  }

  return out
}

const reveal = ref<boolean>(false)

const tokens = computed<Token[]>(() => applyMarks(baseTokens.value))

const masked = computed(() => maskPieces(tokens.value))

const shown = computed(() => (reveal.value ? tokens.value : masked.value.pieces))

const secrets = computed<number>(() => masked.value.count)

const locked = computed<boolean>(() => props.editable && secrets.value > 0 && !reveal.value)

const previewHtml = computed<string>(() => (reveal.value ? bodyText.value : maskText(bodyText.value)))

const baseTokens = computed<Token[]>(() => {
  if (mode.value === 'pretty' && pretty.value !== null) {
    const body = tokenizeBody(pretty.value, language.value)

    return props.head ? [...tokenizeMessage(props.head, contentType.value || null), { text: '\n\n', cls: '' }, ...body] : body
  }

  return tokenizeMessage(rawText.value, contentType.value || null)
})

const hex = computed<string>(() => (mode.value === 'hex' ? hexDump(bytes.value) : ''))

const imageSource = computed<string>(() => {
  if (!isImage.value || !props.body) {
    return ''
  }

  if (props.body.encoding === 'base64') {
    return `data:${contentType.value};base64,${props.body.content}`
  }

  return `data:${contentType.value};charset=utf-8,${encodeURIComponent(props.body.content)}`
})

const sizeLabel = computed<string>(() => {
  const size = props.body?.size ?? bytes.value.length

  if (!size) {
    return ''
  }

  return size < 1024 ? `${size} B` : size < 1048576 ? `${(size / 1024).toFixed(1)} KB` : `${(size / 1048576).toFixed(1)} MB`
})

const isEmpty = computed<boolean>(() => !props.editable && !props.head && !props.body)

/**
 * Copy what the current mode shows.
 */
async function copy(): Promise<void> {
  const prettyText = pretty.value !== null && props.head ? `${props.head}\n\n${pretty.value}` : pretty.value
  const full = mode.value === 'hex' ? hex.value : mode.value === 'pretty' && prettyText !== null ? prettyText : rawText.value
  const text = reveal.value || mode.value === 'hex' ? full : maskText(full)

  try {
    await navigator.clipboard.writeText(text)
    ui.notify('Copied')
  } catch (error) {
    ui.fail(error)
  }
}

/**
 * Keep the highlighted layer under the textarea scrolled with it.
 */
function syncScroll(event: Event): void {
  const area = event.target as HTMLTextAreaElement

  if (highlight.value) {
    highlight.value.scrollTop = area.scrollTop
    highlight.value.scrollLeft = area.scrollLeft
  }
}

/**
 * Tab inserts two spaces instead of leaving the editor.
 */
function onEditorKeydown(event: KeyboardEvent): void {
  if (event.key !== 'Tab' || event.shiftKey) {
    return
  }

  event.preventDefault()

  const area = event.target as HTMLTextAreaElement
  const { selectionStart, selectionEnd } = area

  model.value = `${model.value.slice(0, selectionStart)}  ${model.value.slice(selectionEnd)}`

  requestAnimationFrame(() => area.setSelectionRange(selectionStart + 2, selectionStart + 2))
}
</script>

<template>
  <section class="p-message" :class="{ 'is-wrapped': wrap }">
    <header class="p-message__bar">
      <span v-if="label" class="p-message__label">{{ label }}</span>

      <div v-if="modes.length > 1" class="p-message__modes" role="tablist">
        <button
          v-for="item in modes"
          :key="item"
          type="button"
          role="tab"
          class="p-message__mode"
          :class="{ 'is-active': mode === item }"
          :aria-selected="mode === item"
          @click="mode = item"
        >
          {{ MODE_LABELS[item] }}
        </button>
      </div>

      <span class="p-message__spacer" />

      <span v-if="body?.truncated" class="p-message__flag">truncated</span>
      <span v-if="sizeLabel" class="p-message__meta">{{ sizeLabel }}</span>
      <span v-if="contentType" class="p-message__meta">{{ contentType }}</span>

      <button
        v-if="secrets"
        type="button"
        class="p-message__tool p-message__secrets"
        :class="{ 'is-revealed': reveal }"
        :aria-pressed="reveal"
        :title="reveal ? 'Hide secrets again' : 'Show the masked secrets in this view'"
        @click="reveal = !reveal"
      >
        <PIcon name="eye" :size="13" />
        {{ reveal ? 'Secrets shown' : `${secrets} hidden` }}
      </button>

      <button type="button" class="p-message__tool" :class="{ 'is-on': wrap }" :aria-pressed="wrap" @click="wrap = !wrap">
        Wrap
      </button>

      <a
        v-if="downloadUrl && body"
        class="p-message__tool"
        :href="downloadUrl"
        download
        aria-label="Download the captured bytes"
        title="Download the captured bytes"
      >
        <PIcon name="external" :size="13" />
      </a>

      <button type="button" class="p-message__tool" aria-label="Copy" @click="copy">
        <PIcon name="copy" :size="13" />
      </button>
    </header>

    <div v-if="isEmpty" class="p-message__empty">{{ emptyText }}</div>

    <div v-else-if="locked" class="p-message__locked">
      <div class="p-message__lockbar">
        <PIcon name="lock" :size="13" />
        {{ secrets }} {{ secrets === 1 ? 'secret is' : 'secrets are' }} hidden. Reveal to edit this message.
        <button type="button" @click="reveal = true">Reveal and edit</button>
      </div>
      <pre class="p-message__code p-message__scroll"><span
        v-for="(token, index) in shown"
        :key="index"
        :class="token.cls"
      >{{ token.text }}</span></pre>
    </div>

    <div v-else-if="editable" class="p-message__editor">
      <pre ref="highlight" class="p-message__code p-message__layer" aria-hidden="true"><span
        v-for="(token, index) in tokens"
        :key="index"
        :class="token.cls"
      >{{ token.text }}</span>{{ '\n' }}</pre>
      <textarea
        v-model="model"
        class="p-message__code p-message__input"
        spellcheck="false"
        autocomplete="off"
        autocapitalize="off"
        :aria-label="label || 'Raw message'"
        @scroll="syncScroll"
        @keydown="onEditorKeydown"
      />
    </div>

    <div v-else-if="mode === 'preview'" class="p-message__preview">
      <img v-if="isImage" :src="imageSource" alt="Response image preview" class="p-message__image" />
      <iframe
        v-else
        class="p-message__frame"
        sandbox=""
        referrerpolicy="no-referrer"
        :srcdoc="previewHtml"
        title="Sandboxed HTML preview"
      />
    </div>

    <div v-else-if="mode === 'hex' && secrets && !reveal" class="p-message__empty">
      The body contains hidden secrets. Reveal them to see the raw bytes.
    </div>

    <pre v-else-if="mode === 'hex'" class="p-message__code p-message__scroll">{{ hex }}</pre>

    <pre v-else class="p-message__code p-message__scroll"><span
      v-for="(token, index) in shown"
      :key="index"
      :class="token.cls"
    >{{ token.text }}</span></pre>
  </section>
</template>

<style scoped>
.p-message {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
}

.p-message__bar {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 40px;
  flex-shrink: 0;
  padding: 0 8px 0 12px;
  border-bottom: 1px solid var(--line);
}

.p-message__label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--fg);
  margin-right: 4px;
}

.p-message__modes {
  display: flex;
  gap: 2px;
  padding: 2px;
  border-radius: var(--r-2);
  background: var(--surface-2);
}

.p-message__mode {
  height: 24px;
  padding: 0 9px;
  border-radius: 6px;
  font-size: 12px;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-message__mode:hover {
  color: var(--fg-muted);
}

.p-message__mode.is-active {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow: 0 0 0 1px var(--line);
}

.p-message__spacer {
  flex: 1;
}

.p-message__meta {
  font-size: 11.5px;
  color: var(--fg-faint);
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.p-message__flag {
  font-size: 11px;
  color: var(--warn);
  padding: 1px 6px;
  border-radius: 5px;
  background: var(--sev-medium-bg);
}

.p-message__tool {
  height: 26px;
  min-width: 26px;
  padding: 0 7px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  font-size: 12px;
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-message__tool:hover {
  color: var(--fg);
  background: var(--hover);
}

.p-message__tool.is-on {
  color: var(--fg-muted);
}

.p-message__code {
  margin: 0;
  padding: 12px 14px 16px;
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.7;
  color: var(--fg-muted);
  tab-size: 2;
  white-space: pre;
}

.is-wrapped .p-message__code {
  white-space: pre-wrap;
  word-break: break-all;
}

.p-message__scroll {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.p-message__editor {
  position: relative;
  flex: 1;
  min-height: 0;
}

.p-message__layer,
.p-message__input {
  position: absolute;
  inset: 0;
  overflow: auto;
}

.p-message__layer {
  pointer-events: none;
}

.p-message__input {
  resize: none;
  border: 0;
  outline: none;
  background: transparent;
  color: transparent;
  caret-color: var(--fg);
}

.p-message__input::selection {
  color: transparent;
  background: var(--selection);
}

.p-message__layer::-webkit-scrollbar {
  display: none;
}

.p-message__preview {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  overflow: auto;
  background:
    repeating-conic-gradient(rgba(255, 255, 255, 0.03) 0 25%, transparent 0 50%) 0 0 / 16px 16px;
}

.p-message__image {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: var(--r-1);
}

.p-message__frame {
  width: 100%;
  height: 100%;
  border: 0;
  border-radius: var(--r-2);
  background: #fff;
}

.p-message__secrets {
  gap: 5px;
  color: var(--fg-subtle);
}

.p-message__secrets.is-revealed {
  color: var(--warn);
  background: var(--sev-medium-bg);
}

.p-message__locked {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-message__lockbar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 10px 12px 0;
  padding: 8px 8px 8px 12px;
  border-radius: var(--r-2);
  background: var(--surface-2);
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-message__lockbar button {
  margin-left: auto;
  height: 26px;
  padding: 0 10px;
  border-radius: 6px;
  background: var(--surface-3);
  font-size: 12px;
  font-weight: 500;
  color: var(--fg);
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

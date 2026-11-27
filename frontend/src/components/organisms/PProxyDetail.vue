<script setup lang="ts">
/**
 * Selected-request detail aside: raw request, raw response, headers, and
 * cookies parsed from the real `Cookie` and `Set-Cookie` headers.
 *
 * The summary row comes from the history list; the full exchange is the
 * proxy store's `detail`, loaded when the row is selected.
 */

import { computed, ref, watch } from 'vue'
import PIcon from '../atoms/PIcon.vue'
import PButton from '../atoms/PButton.vue'
import { useProxyStore } from '@/stores/proxy'
import { useUiStore } from '@/stores/ui'
import { formatBytes, methodColor, statusColor } from '@/utils/format'
import type { FlowDetail, HeaderPair, MessageBody } from '@/api/types'
import type { ProxyEntry } from '@/types'

interface Props {
  request: ProxyEntry
}

const props = defineProps<Props>()

const emit = defineEmits<{ repeat: [send: boolean] }>()

type DetailTab = 'request' | 'response' | 'headers' | 'cookies'

interface Cookie {
  name: string
  value: string
  domain: string
  flags: string
}

const proxy = useProxyStore()

const ui = useUiStore()

const tab = ref<DetailTab>('request')

/**
 * Full exchange for this row, or null while it is still loading.
 */
const flow = computed<FlowDetail | null>(() => (proxy.detail?.id === props.request.id ? proxy.detail : null))

const cookies = computed<Cookie[]>(() => {
  if (!flow.value) {
    return []
  }

  const sent = flow.value.request_headers
    .filter(([key]) => key.toLowerCase() === 'cookie')
    .flatMap(([, value]) => value.split(';'))
    .map((pair) => pair.trim())
    .filter(Boolean)
    .map((pair) => {
      const [name = '', ...rest] = pair.split('=')

      return { name, value: rest.join('='), domain: '—', flags: 'sent' }
    })

  const set = flow.value.response_headers
    .filter(([key]) => key.toLowerCase() === 'set-cookie')
    .map(([, value]) => {
      const [pair = '', ...attributes] = value.split(';').map((part) => part.trim())
      const [name = '', ...rest] = pair.split('=')
      const domain = attributes.find((attr) => attr.toLowerCase().startsWith('domain='))
      const flags = attributes.filter((attr) => !attr.includes('=')).join(' ')

      return { name, value: rest.join('='), domain: domain ? domain.slice(7) : '—', flags: flags || 'set' }
    })

  return [...sent, ...set]
})

const tabs = computed<{ id: DetailTab; label: string }[]>(() => [
  { id: 'request', label: 'Request' },
  { id: 'response', label: 'Response' },
  { id: 'headers', label: 'Headers' },
  ...(cookies.value.length ? [{ id: 'cookies' as const, label: 'Cookies' }] : []),
])

const httpVersion = computed<string>(() => {
  const version = flow.value?.http_version

  if (!version) {
    return 'HTTP/1.1'
  }

  return version.toUpperCase().startsWith('HTTP') ? version : `HTTP/${version}`
})

watch(
  () => cookies.value.length,
  (count) => {
    if (!count && tab.value === 'cookies') {
      tab.value = 'request'
    }
  },
)

/**
 * Render a captured body as text, or describe it when it cannot be shown.
 */
function bodyText(body: MessageBody | null): string {
  if (!body || body.size === 0) {
    return ''
  }

  if (body.encoding === 'base64') {
    return `[binary body, ${body.size.toLocaleString()} bytes]`
  }

  return body.content
}

function headerLines(headers: HeaderPair[]): string {
  return headers.map(([key, value]) => `${key}: ${value}`).join('\n')
}

function shellQuote(value: string): string {
  return `'${value.replace(/'/g, `'\\''`)}'`
}

/**
 * Copy the request as a cURL command. Binary bodies are left out.
 */
async function copyCurl(): Promise<void> {
  if (!flow.value) {
    return
  }

  const parts = [`curl -X ${flow.value.method} ${shellQuote(flow.value.url)}`]

  for (const [key, value] of flow.value.request_headers) {
    if (key.toLowerCase() !== 'content-length') {
      parts.push(`-H ${shellQuote(`${key}: ${value}`)}`)
    }
  }

  const body = flow.value.request_body
  const binary = body?.encoding === 'base64'

  if (body && body.size > 0 && !binary) {
    parts.push(`--data-raw ${shellQuote(body.content)}`)
  }

  try {
    await navigator.clipboard.writeText(parts.join(' \\\n  '))
    ui.notify(binary ? 'Copied cURL command (binary body left out)' : 'Copied cURL command')
  } catch {
    ui.notify('Clipboard is not available here', 'danger')
  }
}
</script>

<template>
  <aside class="p-proxy-detail">
    <header class="p-proxy-detail__head">
      <div class="p-proxy-detail__id">
        {{ request.source === 'replay' ? 'Replay' : 'Request' }} · #{{ request.id }}
      </div>

      <div class="p-proxy-detail__line">
        <span
          class="pill p-proxy-detail__method"
          :style="{ background: methodColor(request.method), color: 'var(--accent-text)' }"
        >{{ request.method }}</span>
        <span class="p-proxy-detail__url">
          {{ request.scheme }}://{{ request.host }}{{ request.path }}
        </span>
      </div>

      <div class="p-proxy-detail__quick">
        <PButton size="sm" variant="ghost" :disabled="!flow" @click="emit('repeat', true)">
          <template #icon><PIcon name="refresh" :size="11" /></template>Replay
        </PButton>
        <PButton size="sm" variant="ghost" :disabled="!flow" @click="emit('repeat', false)">
          <template #icon><PIcon name="arrow-right" :size="11" /></template>To repeater
        </PButton>
        <PButton size="sm" variant="ghost" :disabled="!flow" @click="copyCurl">
          <template #icon><PIcon name="copy" :size="11" /></template>cURL
        </PButton>
      </div>
    </header>

    <div class="p-proxy-detail__tabs">
      <button
        v-for="t in tabs"
        :key="t.id"
        type="button"
        class="p-proxy-detail__tab"
        :class="{ 'is-active': tab === t.id }"
        @click="tab = t.id"
      >{{ t.label }}</button>
    </div>

    <div class="p-proxy-detail__body">
      <div v-if="!flow" class="p-proxy-detail__note">Loading exchange…</div>

      <template v-else-if="tab === 'request'">
        <pre class="p-proxy-detail__pre"><code><span :style="{ color: methodColor(flow.method) }">{{ flow.method }}</span> <span class="p-proxy-detail__path">{{ request.path }}</span> {{ httpVersion }}
<template v-for="([k, v], i) in flow.request_headers" :key="i"><span class="p-proxy-detail__h">{{ k }}:</span> {{ v }}
</template><template v-if="bodyText(flow.request_body)">
{{ bodyText(flow.request_body) }}</template></code></pre>

        <div v-if="flow.request_body?.truncated" class="p-proxy-detail__note">
          Body truncated · {{ formatBytes(flow.request_body.size) }} in total
        </div>
      </template>

      <template v-else-if="tab === 'response'">
        <div v-if="flow.error" class="p-proxy-detail__note p-proxy-detail__note--err">
          Request failed: {{ flow.error }}
        </div>

        <div v-else-if="flow.status_code === null" class="p-proxy-detail__note">No response was recorded.</div>

        <template v-else>
          <pre class="p-proxy-detail__pre"><code>{{ httpVersion }} <span :style="{ color: statusColor(flow.status_code) }">{{ flow.status_code }}</span><template v-if="flow.duration_ms !== null"> <span class="p-proxy-detail__h">· {{ flow.duration_ms }}ms</span></template>
<template v-for="([k, v], i) in flow.response_headers" :key="i"><span class="p-proxy-detail__h">{{ k }}:</span> {{ v }}
</template><template v-if="bodyText(flow.response_body)">
{{ bodyText(flow.response_body) }}</template></code></pre>

          <div v-if="flow.response_body?.truncated" class="p-proxy-detail__note">
            Body truncated · {{ formatBytes(flow.response_body.size) }} in total
          </div>
        </template>
      </template>

      <div v-else-if="tab === 'headers'" class="p-proxy-detail__headers">
        <div class="p-proxy-detail__hgroup">
          <div class="label p-proxy-detail__hgroup-label">Request headers</div>
          <div class="p-proxy-detail__htable">
            <div v-for="([k, v], i) in flow.request_headers" :key="i" class="p-proxy-detail__hrow">
              <span class="p-proxy-detail__hkey">{{ k }}</span>
              <span class="p-proxy-detail__hval">{{ v }}</span>
            </div>
            <div v-if="!flow.request_headers.length" class="p-proxy-detail__hrow">
              <span class="p-proxy-detail__hkey">None</span>
            </div>
          </div>
        </div>

        <div class="p-proxy-detail__hgroup">
          <div class="label p-proxy-detail__hgroup-label">Response headers</div>
          <div class="p-proxy-detail__htable">
            <div v-for="([k, v], i) in flow.response_headers" :key="i" class="p-proxy-detail__hrow">
              <span class="p-proxy-detail__hkey">{{ k }}</span>
              <span class="p-proxy-detail__hval">{{ v }}</span>
            </div>
            <div v-if="!flow.response_headers.length" class="p-proxy-detail__hrow">
              <span class="p-proxy-detail__hkey">None</span>
            </div>
          </div>
        </div>
      </div>

      <div v-else-if="tab === 'cookies'" class="p-proxy-detail__cookies">
        <div class="label p-proxy-detail__hgroup-label">Cookies</div>
        <div class="p-proxy-detail__ctable">
          <div v-for="h in ['Name', 'Value', 'Domain', 'Flags']" :key="h" class="label p-proxy-detail__chead">
            {{ h }}
          </div>
          <template v-for="(c, ri) in cookies" :key="ri">
            <div class="p-proxy-detail__ccell is-name" :title="c.name">{{ c.name }}</div>
            <div class="p-proxy-detail__ccell" :title="c.value">{{ c.value }}</div>
            <div class="p-proxy-detail__ccell" :title="c.domain">{{ c.domain }}</div>
            <div class="p-proxy-detail__ccell" :title="c.flags">{{ c.flags }}</div>
          </template>
        </div>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.p-proxy-detail {
  width: 480px;
  flex-shrink: 0;
  border-left: 1px solid var(--line);
  background: var(--bg-elev);
  display: flex;
  flex-direction: column;
}

.p-proxy-detail__head {
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
}

.p-proxy-detail__id {
  font-size: 10.5px;
  font-family: var(--font-mono);
  color: var(--fg-subtle);
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.p-proxy-detail__line {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.p-proxy-detail__method {
  font-family: var(--font-mono);
  font-weight: 600;
  border: 0;
}

.p-proxy-detail__url {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  min-width: 0;
}

.p-proxy-detail__quick {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.p-proxy-detail__tabs {
  display: flex;
  border-bottom: 1px solid var(--line);
  padding: 0 16px;
  flex-shrink: 0;
}

.p-proxy-detail__tab {
  padding: 8px 10px;
  font-size: var(--t-sm);
  font-weight: 500;
  color: var(--fg-subtle);
  border-bottom: 1.5px solid transparent;
  margin-bottom: -1px;
}

.p-proxy-detail__tab.is-active {
  color: var(--fg);
  border-bottom-color: var(--fg);
}

.p-proxy-detail__body {
  flex: 1;
  overflow: auto;
  min-height: 0;
}

.p-proxy-detail__pre {
  margin: 0;
  padding: 16px;
  font-family: var(--font-mono);
  font-size: 11px;
  line-height: 1.7;
  color: var(--fg);
  white-space: pre-wrap;
  word-break: break-all;
}

.p-proxy-detail__h {
  color: var(--fg-subtle);
}

.p-proxy-detail__path {
  color: var(--accent);
}

.p-proxy-detail__headers {
  padding: 12px;
}

.p-proxy-detail__hgroup {
  margin-bottom: 14px;
}

.p-proxy-detail__hgroup-label {
  margin-bottom: 6px;
  padding: 0 4px;
}

.p-proxy-detail__htable {
  border: 1px solid var(--line);
  border-radius: var(--r-2);
  background: var(--surface);
}

.p-proxy-detail__hrow {
  display: grid;
  grid-template-columns: 160px 1fr;
  padding: 6px 10px;
  gap: 12px;
  align-items: baseline;
  border-top: 1px solid var(--line-soft);
  font-family: var(--font-mono);
  font-size: 11px;
}

.p-proxy-detail__hrow:first-child {
  border-top: 0;
}

.p-proxy-detail__hkey {
  color: var(--fg-subtle);
}

.p-proxy-detail__hval {
  color: var(--fg);
  word-break: break-all;
}

.p-proxy-detail__cookies {
  padding: 12px;
}

.p-proxy-detail__ctable {
  display: grid;
  grid-template-columns: 110px 1fr 80px 60px;
  border: 1px solid var(--line);
  border-radius: var(--r-2);
  background: var(--surface);
  overflow: hidden;
}

.p-proxy-detail__chead {
  padding: 6px 10px;
  border-bottom: 1px solid var(--line);
  background: var(--bg-elev);
}

.p-proxy-detail__ccell {
  padding: 6px 10px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--fg-muted);
  border-top: 1px solid var(--line-soft);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-proxy-detail__ccell.is-name {
  color: var(--fg);
}

.p-proxy-detail__note {
  padding: 0 16px 16px;
  font-size: 11px;
  color: var(--fg-subtle);
}

.p-proxy-detail__note:first-child {
  padding-top: 16px;
}

.p-proxy-detail__note--err {
  color: var(--err);
  font-family: var(--font-mono);
  word-break: break-word;
}
</style>

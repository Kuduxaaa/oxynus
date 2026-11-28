<script setup lang="ts">
/**
 * Detail of the selected exchange.
 *
 * A compact summary sits on top, with the request's bookmark, tags and
 * note under it. Below them the request and the response are kept
 * clearly apart. Beside the table (`layout` right) they show one at a
 * time behind a segmented switch, or stacked in Split layout with a
 * draggable divider. Below the table (`layout` bottom) they sit side by
 * side, each with its own toolbar, and fall back to the switch when the
 * detail is narrower than 900px; the switch then only appears when
 * there are Cookies or Messages to switch to. Cookies sent and set get their own view
 * when there are any, and a WebSocket session gets Messages (opened by
 * default for a session). The chosen view, Split and both ratios are
 * remembered as interface preferences. An agent's highlight in the
 * request or the response brings that part into view.
 */

import { useElementSize, useLocalStorage } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import PFlowAnnotations from './PFlowAnnotations.vue'
import PObjectNotes from '@/components/notes/PObjectNotes.vue'
import PProxyCookieTable from './PProxyCookieTable.vue'
import PProxyDetailHeader from './PProxyDetailHeader.vue'
import PProxyDetailMessages from './PProxyDetailMessages.vue'
import PProxyDetailSwitch from './PProxyDetailSwitch.vue'
import PWsSession from '@/components/proxy/websocket/PWsSession.vue'
import { useDetailLayout } from '@/composables/useDetailLayout'
import { useProxyStore } from '@/stores/proxy'
import { useUiControlStore } from '@/stores/uiControl'
import { exchangeCookies, type Cookie } from '@/utils/cookies'
import { sideBySide, type DetailLayout } from '@/utils/detailLayout'
import type { FlowDetail } from '@/api/types'
import type { ProxyEntry } from '@/types'

type View = 'request' | 'response' | 'cookies' | 'messages'

interface Props {
  request:    ProxyEntry
  noteFocus?: number
  layout?:    DetailLayout
}

const props = withDefaults(defineProps<Props>(), {
  noteFocus: 0,
  layout:    'right',
})

const tagsOpen = defineModel<boolean>('tagsOpen', { default: false })

const emit = defineEmits<{ repeat: [send: boolean] }>()

const proxy = useProxyStore()
const control = useUiControlStore()
const prefs = useDetailLayout('history')

const view = useLocalStorage<View>('phantom.detail.view', 'response')
const split = useLocalStorage<boolean>('phantom.detail.split', false)
const ratio = useLocalStorage<number>('phantom.detail.ratio', 0.45)

const root = ref<HTMLElement | null>(null)
const { width } = useElementSize(root)

const below = computed<boolean>(() => props.layout === 'bottom')
const columns = computed<boolean>(() => below.value && sideBySide(width.value))

const flow = computed<FlowDetail | null>(() => (proxy.detail?.id === props.request.id ? proxy.detail : null))

const cookies = computed<Cookie[]>(() => (flow.value ? exchangeCookies(flow.value.request_headers, flow.value.response_headers) : []))

const isSession = computed<boolean>(() => props.request.kind === 'websocket')

const messages = computed<number | null>(() => {
  const summary = flow.value?.websocket ?? props.request.ws

  return isSession.value ? (summary ? summary.client_frames + summary.server_frames : 0) : null
})

const activeView = computed<View>(() => {
  if (view.value === 'cookies' && !cookies.value.length) return 'response'
  if (view.value === 'messages' && !isSession.value) return 'response'

  return view.value
})

const paired = computed<boolean>(() => (below.value ? columns.value : split.value))
const together = computed<boolean>(() => paired.value && activeView.value !== 'cookies' && activeView.value !== 'messages')
const showRequest = computed<boolean>(() => activeView.value === 'request' || together.value)
const showResponse = computed<boolean>(() => activeView.value === 'response' || together.value)

const pairRatio = computed<number>({
  get: () => (columns.value ? prefs.messageRatio.value : ratio.value),
  set: (value) => {
    if (columns.value) {
      prefs.messageRatio.value = value
    } else {
      ratio.value = value
    }
  },
})

watch(split, (value) => {
  if (value && (view.value === 'cookies' || view.value === 'messages')) {
    view.value = 'response'
  }
})

watch(() => props.request.id, () => {
  if (isSession.value) {
    view.value = 'messages'
  }
}, { immediate: true })

watch(() => control.mark, (mark) => {
  const part = mark?.key.split(':')

  if (part && part[0] === 'flow' && Number(part[1]) === props.request.id && !together.value && (part[2] === 'request' || part[2] === 'response')) {
    view.value = part[2]
  }
}, { immediate: true })
</script>

<template>
  <aside ref="root" class="p-detail" :class="{ 'is-below': below }">
    <PProxyDetailHeader :request="request" :flow="flow" :inline="below" @repeat="(send: boolean) => emit('repeat', send)" />

    <div class="p-detail__bar">
      <PProxyDetailSwitch
        v-if="!(columns && !cookies.length && messages === null)"
        v-model:view="view"
        v-model:split="split"
        :active="activeView"
        :together="together"
        :splittable="!below"
        :status="request.status"
        :cookies="cookies.length"
        :messages="messages"
      />

      <PFlowAnnotations v-model:tags-open="tagsOpen" :request="request" :note="flow?.note" :loaded="Boolean(flow)" :note-focus="noteFocus" />

      <PObjectNotes class="p-detail__notes" kind="flow" :id="request.id" :label="`${request.method} ${request.host}${request.path}`" compact />
    </div>

    <div v-if="!flow" class="p-detail__loading" role="status" aria-busy="true" aria-label="Loading">
      <div v-for="line in 7" :key="line" class="phantom-skeleton p-detail__bone" :style="{ width: `${92 - line * 8}%` }" aria-hidden="true" />
    </div>

    <PProxyCookieTable v-else-if="activeView === 'cookies'" :cookies="cookies" />

    <PWsSession v-else-if="activeView === 'messages'" :flow-id="request.id" :summary="flow.websocket ?? request.ws" />

    <PProxyDetailMessages
      v-else
      v-model:ratio="pairRatio"
      :flow="flow"
      :show-request="showRequest"
      :show-response="showResponse"
      :direction="columns ? 'columns' : 'rows'"
    />
  </aside>
</template>

<style scoped>
.p-detail {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-detail__loading {
  display: grid;
  gap: 10px;
  padding: 8px 18px;
}

.p-detail__bone {
  height: 12px;
}

.p-detail__bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 10px;
  padding: 0 14px 10px 18px;
}

.p-detail__bar :deep(.p-detail__switch) {
  padding: 0;
  margin-right: auto;
}

.p-detail__bar :deep(.p-annot) {
  flex: 0 1 auto;
  padding: 0;
}

.p-detail__bar :deep(.p-annot:has(textarea)) {
  flex: 1 1 100%;
  order: 3;
}

.p-detail__notes {
  margin: 0;
}

.p-detail__bar:has(textarea) .p-detail__notes {
  order: 5;
}

.p-detail__bar :deep(.p-object-notes:not(.p-object-notes__quiet)) {
  flex: 1 1 100%;
  order: 4;
}
</style>

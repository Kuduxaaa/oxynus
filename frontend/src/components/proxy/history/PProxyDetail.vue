<script setup lang="ts">
/**
 * Detail of the selected exchange.
 *
 * A compact summary sits on top, with the request's bookmark, tags and
 * note under it. Below them the request and the response
 * are kept clearly apart: either one at a time behind a segmented switch,
 * or both in Split layout as two separate cards with a draggable divider.
 * Cookies sent and set get their own view when there are any. The chosen
 * view, layout and split ratio are remembered as interface preferences.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, watch } from 'vue'
import PSplitDivider from '@/components/atoms/PSplitDivider.vue'
import PRequestFailure from '@/components/proxy/PRequestFailure.vue'
import PMessageView from '@/components/proxy/message/PMessageView.vue'
import PFlowAnnotations from './PFlowAnnotations.vue'
import PProxyCookieTable from './PProxyCookieTable.vue'
import PProxyDetailHeader from './PProxyDetailHeader.vue'
import PProxyDetailSwitch from './PProxyDetailSwitch.vue'
import { useProxyStore } from '@/stores/proxy'
import { useVaultsStore } from '@/stores/vaults'
import { API_BASE } from '@/api/http'
import { exchangeCookies, type Cookie } from '@/utils/cookies'
import { requestHead, responseHead } from '@/utils/httpMessage'
import type { FlowDetail } from '@/api/types'
import type { ProxyEntry } from '@/types'

type View = 'request' | 'response' | 'cookies'

interface Props {
  request:    ProxyEntry
  noteFocus?: number
}

const props = withDefaults(defineProps<Props>(), {
  noteFocus: 0,
})

const tagsOpen = defineModel<boolean>('tagsOpen', { default: false })

const emit = defineEmits<{ repeat: [send: boolean] }>()

const proxy = useProxyStore()
const vaults = useVaultsStore()

const view = useLocalStorage<View>('phantom.detail.view', 'response')
const split = useLocalStorage<boolean>('phantom.detail.split', false)
const ratio = useLocalStorage<number>('phantom.detail.ratio', 0.45)

const flow = computed<FlowDetail | null>(() => (proxy.detail?.id === props.request.id ? proxy.detail : null))

const cookies = computed<Cookie[]>(() => (flow.value ? exchangeCookies(flow.value.request_headers, flow.value.response_headers) : []))

const activeView = computed<View>(() => (view.value === 'cookies' && !cookies.value.length ? 'response' : view.value))

const showRequest = computed<boolean>(() => activeView.value === 'request' || (split.value && activeView.value !== 'cookies'))
const showResponse = computed<boolean>(() => activeView.value === 'response' || (split.value && activeView.value !== 'cookies'))

watch(split, (value) => {
  if (value && view.value === 'cookies') {
    view.value = 'response'
  }
})

function bodyUrl(part: 'request' | 'response'): string | null {
  return vaults.activeId === null ? null : `${API_BASE}/vaults/${vaults.activeId}/flows/${props.request.id}/body/${part}`
}
</script>

<template>
  <aside class="p-detail">
    <PProxyDetailHeader :request="request" :flow="flow" @repeat="(send: boolean) => emit('repeat', send)" />

    <PFlowAnnotations v-model:tags-open="tagsOpen" :request="request" :note="flow?.note" :loaded="Boolean(flow)" :note-focus="noteFocus" />

    <PProxyDetailSwitch v-model:view="view" v-model:split="split" :active="activeView" :status="request.status" :cookies="cookies.length" />

    <div v-if="!flow" class="p-detail__loading">
      <div v-for="line in 7" :key="line" class="phantom-skeleton p-detail__bone" :style="{ width: `${92 - line * 8}%` }" />
    </div>

    <PProxyCookieTable v-else-if="activeView === 'cookies'" :cookies="cookies" />

    <div
      v-else
      class="p-detail__stack"
      :class="{ 'is-split': split }"
      :style="split ? { gridTemplateRows: `minmax(0, ${ratio}fr) 10px minmax(0, ${1 - ratio}fr)` } : undefined"
    >
      <section v-if="showRequest" class="p-detail__card">
        <PMessageView
          label="Request"
          :head="requestHead(flow)"
          :body="flow.request_body"
          :download-url="bodyUrl('request')"
          :flow-id="flow.id"
          part="request"
        />
      </section>

      <PSplitDivider
        v-if="split"
        v-model="ratio"
        orientation="horizontal"
        :min="0.2"
        :max="0.8"
        :reset="0.45"
        :step="0.05"
        label="Resize request and response"
      />

      <section v-if="showResponse" class="p-detail__card">
        <PRequestFailure v-if="flow.error" :error="flow.error" :host="flow.host" />

        <PMessageView
          v-else
          label="Response"
          :flow-id="flow.id"
          part="response"
          :head="responseHead(flow)"
          :body="flow.response_body"
          :mime="flow.mime_type"
          :download-url="bodyUrl('response')"
          empty-text="No response was recorded"
        />
      </section>
    </div>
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

.p-detail__stack {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-rows: minmax(0, 1fr);
  padding: 0 10px 10px;
}

.p-detail__card {
  min-height: 0;
  display: flex;
  flex-direction: column;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: hidden;
}


.p-detail__loading {
  display: grid;
  gap: 10px;
  padding: 8px 18px;
}

.p-detail__bone {
  height: 12px;
}
</style>

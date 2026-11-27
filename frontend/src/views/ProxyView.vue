<script setup lang="ts">
/**
 * Proxy page.
 *
 * The sidebar switches between the proxy tools (History, Intercept,
 * Repeater, Comparer, Timeline, Settings), the scope view and the hosts seen in
 * history. The sheet has one compact header with two independent
 * switches, capture and intercept, then the active tool. The repeater stays mounted (hidden with `v-show`) so its tabs
 * survive switching tools; requests reach it through its `open` method.
 */

import { computed, onMounted, ref } from 'vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PProxyHeader from '@/components/proxy/PProxyHeader.vue'
import PProxySidebar from '@/components/proxy/PProxySidebar.vue'
import PProxyComparerPane from '@/components/proxy/comparer/PProxyComparerPane.vue'
import PProxyHistoryPane from '@/components/proxy/history/PProxyHistoryPane.vue'
import PProxyInterceptPane from '@/components/proxy/intercept/PProxyInterceptPane.vue'
import PProxyRepeaterPane from '@/components/proxy/repeater/PProxyRepeaterPane.vue'
import PProxySettings from '@/components/proxy/settings/PProxySettings.vue'
import PProxyTimelinePane from '@/components/proxy/timeline/PProxyTimelinePane.vue'
import { useProxyTools, type ProxyScope, type ProxyTool } from '@/composables/useProxyTools'
import { useInterceptStore } from '@/stores/intercept'
import { useProxyStore } from '@/stores/proxy'
import { useRoute } from 'vue-router'

const proxy = useProxyStore()
const intercept = useInterceptStore()

const TOOLS: ProxyTool[] = ['history', 'intercept', 'repeater', 'comparer', 'timeline', 'settings']

const route = useRoute()

const requested = String(route.query.tool ?? '') as ProxyTool
const tool = ref<ProxyTool>(TOOLS.includes(requested) ? requested : 'history')
const scope = ref<ProxyScope>('all')
const hostFilter = ref<string | null>(typeof route.query.host === 'string' ? route.query.host : null)
const repeater = ref<InstanceType<typeof PProxyRepeaterPane> | null>(null)

const { tools } = useProxyTools(() => repeater.value?.count ?? 0)

const title = computed<string>(() => tools.value.find((item) => item.id === tool.value)?.label ?? 'Proxy')

onMounted(() => void intercept.load())

/**
 * Load the selected flow into the repeater, optionally sending it at once.
 */
function repeat(send: boolean): void {
  if (!proxy.detail || !repeater.value) {
    return
  }

  repeater.value.open(proxy.detail, send)
  tool.value = 'repeater'
}
</script>

<template>
  <PProxySidebar v-model:tool="tool" v-model:scope="scope" v-model:host="hostFilter" :tools="tools" />

  <PMainPanel>
    <PProxyHeader :title="title" :tool="tool" @cleared="hostFilter = null" />

    <PProxyHistoryPane
      v-if="tool === 'history'"
      v-model:host="hostFilter"
      :in-scope-only="scope === 'in-scope'"
      @repeat="repeat"
      @compared="(full: boolean) => full && (tool = 'comparer')"
    />

    <PProxyInterceptPane v-else-if="tool === 'intercept'" />

    <PProxyComparerPane v-else-if="tool === 'comparer'" />

    <PProxyTimelinePane v-else-if="tool === 'timeline'" />

    <PProxySettings v-else-if="tool === 'settings'" />

    <PProxyRepeaterPane v-show="tool === 'repeater'" ref="repeater" />
  </PMainPanel>
</template>

<script setup lang="ts">
/**
 * Sidebar of the proxy page.
 *
 * Switches between the proxy tools, the scope view (all traffic, only
 * in-scope hosts, bookmarked requests or a saved view, pinned views first)
 * and the hosts seen in history, busiest first. Picking a scope, view or
 * host jumps back to History; picking the selected host again clears the
 * host filter. `tool`, `scope` and `host` are bound with `v-model`.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PProxyViewList from './PProxyViewList.vue'
import type { ProxyScope, ProxyTool, ToolItem } from '@/composables/useProxyTools'
import { useAnnotationsStore } from '@/stores/annotations'
import { useProxyStore } from '@/stores/proxy'
import { viewIdOf } from '@/utils/historyQuery'

interface Props {
  tools: ToolItem[]
}

defineProps<Props>()

const tool = defineModel<ProxyTool>('tool', { required: true })
const scope = defineModel<ProxyScope>('scope', { required: true })
const host = defineModel<string | null>('host', { required: true })

const proxy = useProxyStore()
const annotations = useAnnotationsStore()

const activeView = computed<number | null>(() => viewIdOf(scope.value))

const sortedHosts = computed(() => [...proxy.hosts].sort((a, b) => b.count - a.count))

const totalCount = computed<number>(() => proxy.hosts.reduce((sum, item) => sum + item.count, 0))

const inScopeCount = computed<number>(() =>
  proxy.hosts.filter((item) => item.in_scope).reduce((sum, item) => sum + item.count, 0),
)

function pickHost(value: string | null): void {
  host.value = host.value === value ? null : value
  tool.value = 'history'
}

function pickScope(value: ProxyScope): void {
  scope.value = value
  host.value = null
  tool.value = 'history'
}

function removed(id: number): void {
  if (activeView.value === id) {
    scope.value = 'all'
  }
}
</script>

<template>
  <PSecondaryNav title="Proxy">
    <nav class="p-proxy-nav" aria-label="Proxy tools">
      <button
        v-for="item in tools"
        :key="item.id"
        type="button"
        class="p-proxy-nav__item"
        :class="{ 'is-active': tool === item.id }"
        :aria-current="tool === item.id ? 'page' : undefined"
        @click="tool = item.id"
      >
        <PIcon :name="item.icon" :size="15" />
        <span>{{ item.label }}</span>
        <span v-if="item.urgent" class="p-proxy-nav__badge">{{ item.count }}</span>
        <span v-else-if="item.count" class="p-proxy-nav__count">{{ item.count.toLocaleString() }}</span>
      </button>
    </nav>

    <div class="p-proxy-group">
      <div class="p-proxy-group__label">Traffic</div>

      <button type="button" class="p-proxy-nav__item" :class="{ 'is-active': scope === 'all' && !host }" @click="pickScope('all')">
        <span>All traffic</span>
        <span class="p-proxy-nav__count">{{ totalCount.toLocaleString() }}</span>
      </button>

      <button type="button" class="p-proxy-nav__item" :class="{ 'is-active': scope === 'in-scope' && !host }" @click="pickScope('in-scope')">
        <span>In scope</span>
        <span class="p-proxy-nav__count">{{ inScopeCount.toLocaleString() }}</span>
      </button>

      <button type="button" class="p-proxy-nav__item" :class="{ 'is-active': scope === 'bookmarked' && !host }" @click="pickScope('bookmarked')">
        <span>Bookmarked</span>
      </button>

      <PProxyViewList :views="annotations.pinnedViews" :active="activeView" @pick="(id: number) => pickScope(`view:${id}`)" @removed="removed" />
    </div>

    <div v-if="annotations.otherViews.length" class="p-proxy-group">
      <div class="p-proxy-group__label">Saved views <span>{{ annotations.otherViews.length }}</span></div>

      <PProxyViewList :views="annotations.otherViews" :active="activeView" @pick="(id: number) => pickScope(`view:${id}`)" @removed="removed" />
    </div>

    <div v-if="sortedHosts.length" class="p-proxy-group">
      <div class="p-proxy-group__label">Hosts <span>{{ sortedHosts.length }}</span></div>

      <button
        v-for="item in sortedHosts"
        :key="item.host"
        type="button"
        class="p-proxy-host"
        :class="{ 'is-active': host === item.host }"
        :title="item.in_scope ? item.host : `${item.host} · out of scope`"
        @click="pickHost(item.host)"
      >
        <span class="p-proxy-host__dot" :class="{ 'is-in': item.in_scope }" />
        <span class="p-proxy-host__name">{{ item.host }}</span>
        <span class="p-proxy-nav__count">{{ item.count.toLocaleString() }}</span>
      </button>
    </div>
  </PSecondaryNav>
</template>

<style scoped>
.p-proxy-nav {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-proxy-nav__item {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 32px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 13px;
  color: var(--fg-muted);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-proxy-nav__item svg {
  color: var(--fg-faint);
}

.p-proxy-nav__item:hover:not(.is-planned) {
  background: var(--hover);
  color: var(--fg);
}

.p-proxy-nav__item.is-active {
  background: var(--active);
  color: var(--fg);
}

.p-proxy-nav__item.is-active svg {
  color: var(--fg-muted);
}

.p-proxy-nav__item.is-planned {
  color: var(--fg-faint);
  cursor: default;
}

.p-proxy-nav__count {
  margin-left: auto;
  font-size: 12px;
  color: var(--fg-faint);
  font-variant-numeric: tabular-nums;
}

.p-proxy-nav__badge {
  margin-left: auto;
  min-width: 20px;
  height: 18px;
  padding: 0 6px;
  border-radius: 9px;
  background: var(--accent);
  font-size: 11px;
  font-weight: 600;
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  animation: p-proxy-badge 1.8s var(--ease-in-out) infinite;
}

@keyframes p-proxy-badge {
  50% {
    box-shadow: 0 0 0 4px var(--accent-soft);
  }
}

.p-proxy-group {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin-top: 18px;
}

.p-proxy-group__label {
  display: flex;
  justify-content: space-between;
  padding: 0 8px 6px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-proxy-host {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 30px;
  padding: 0 8px;
  border-radius: var(--r-2);
  font-size: 13px;
  color: var(--fg-muted);
  text-align: left;
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}

.p-proxy-host:hover {
  background: var(--hover);
  color: var(--fg);
}

.p-proxy-host.is-active {
  background: var(--active);
  color: var(--fg);
}

.p-proxy-host__dot {
  width: 6px;
  height: 6px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--fg-faint);
  opacity: 0.6;
}

.p-proxy-host__dot.is-in {
  background: var(--ok);
  opacity: 1;
}

.p-proxy-host__name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>

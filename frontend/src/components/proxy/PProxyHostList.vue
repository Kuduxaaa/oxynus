<script setup lang="ts">
/**
 * The hosts seen in the proxy history with their request counts and
 * scope state; picking one filters the history to it. Right click (or
 * Shift+F10) on a host: filter to it or clear the filter, scan it, open
 * it in the browser, add it to or remove it from scope, exclude it, or
 * copy it (`hostMenu`).
 */

import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { HostSummary } from '@/api/types'
import { useFlowActions } from '@/composables/useFlowActions'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { onMenuKey } from '@/utils/menuKey'
import { hostMenu, type HostAction } from '@/utils/menus/proxy'

interface Props {
  hosts:  HostSummary[]
  active: string | null
}

defineProps<Props>()

const emit = defineEmits<{ pick: [host: string] }>()

const actions = useFlowActions()
const menu = useObjectMenu()

function run(item: HostSummary, action: HostAction): void {
  switch (action) {
    case 'filter':
    case 'clear':   emit('pick', item.host); break
    case 'scan':    void actions.scanHost(item); break
    case 'browse':  window.open(`https://${item.host}`, '_blank', 'noopener,noreferrer'); break
    case 'scope':   void actions.addToScope(item.host); break
    case 'unscope': void actions.removeFromScope(item.host); break
    case 'exclude': void actions.excludeHost(item.host); break
    case 'copy':    void menu.copy(item.host, 'Host copied'); break
  }
}
</script>

<template>
  <div class="p-proxy-group">
    <div class="p-proxy-group__label">Hosts <span>{{ hosts.length }}</span></div>

    <ContextMenu v-for="item in hosts" :key="item.host" :modal="false">
      <ContextMenuTrigger as-child>
        <button
          type="button"
          class="p-proxy-host"
          :class="{ 'is-active': active === item.host }"
          :title="item.in_scope ? item.host : `${item.host} · out of scope`"
          @click="emit('pick', item.host)"
          @keydown="onMenuKey"
        >
          <span class="p-proxy-host__dot" :class="{ 'is-in': item.in_scope }" />
          <span class="p-proxy-host__name">{{ item.host }}</span>
          <span class="p-proxy-nav__count">{{ item.count.toLocaleString() }}</span>
        </button>
      </ContextMenuTrigger>

      <PObjectMenu :items="hostMenu(item, active === item.host)" :label="item.host" mono @pick="(action: HostAction) => run(item, action)" />
    </ContextMenu>
  </div>
</template>
<style scoped>
.p-proxy-nav__count {
  margin-left: auto;
  font-size: 12px;
  color: var(--fg-faint);
  font-variant-numeric: tabular-nums;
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

.p-proxy-host:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--focus);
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

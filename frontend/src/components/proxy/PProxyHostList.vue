<script setup lang="ts">
/**
 * The hosts seen in the proxy history with their request counts and
 * scope state, as a list or grouped by site (`api.app.example.com` under
 * `example.com`), with a filter field; picking one filters the history to
 * it. Groups expand and collapse; the group of the picked host stays
 * open. Right click (or Shift+F10) on a host: filter to it or clear the
 * filter, scan it, open it in the browser, add it to or remove it from
 * scope, exclude it, or copy it (`hostMenu`). The grouping choice is an
 * interface preference kept on this device.
 */

import { computed, ref } from 'vue'
import { useLocalStorage } from '@vueuse/core'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { HostSummary } from '@/api/types'
import { useFlowActions } from '@/composables/useFlowActions'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { filterHosts, groupHosts, siteOf } from '@/utils/hostTree'
import { onMenuKey } from '@/utils/menuKey'
import { hostMenu, type HostAction } from '@/utils/menus/proxy'

interface Props {
  hosts:  HostSummary[]
  active: string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{ pick: [host: string] }>()

const actions = useFlowActions()
const menu = useObjectMenu()

const query = ref<string>('')
const grouped = useLocalStorage<boolean>('phantom.proxy.hostsBySite', false)
const opened = ref<Set<string>>(new Set())

const shown = computed<HostSummary[]>(() => filterHosts(props.hosts, query.value))
const groups = computed(() => groupHosts(shown.value))

function isOpen(site: string, size: number): boolean {
  return size === 1 || query.value.trim() !== '' || opened.value.has(site) || (props.active !== null && siteOf(props.active) === site)
}

function toggle(site: string): void {
  const next = new Set(opened.value)

  if (next.has(site)) {
    next.delete(site)
  } else {
    next.add(site)
  }

  opened.value = next
}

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

    <div class="p-proxy-host__tools">
      <input v-model="query" class="p-proxy-host__search" type="search" placeholder="Filter hosts" aria-label="Filter hosts" @keydown.esc="query = ''" />
      <button type="button" class="p-proxy-host__mode" :aria-pressed="grouped" :title="grouped ? 'Show as a list' : 'Group by site'" :aria-label="grouped ? 'Show as a list' : 'Group by site'" @click="grouped = !grouped">
        <PIcon :name="grouped ? 'list' : 'layers'" :size="13" />
      </button>
    </div>

    <p v-if="!shown.length" class="p-proxy-host__empty">No host matches</p>

    <template v-for="group in grouped ? groups : [{ site: '', count: 0, in_scope: false, hosts: shown }]" :key="group.site || 'all'">
      <button
        v-if="grouped && group.hosts.length > 1"
        type="button"
        class="p-proxy-host"
        :aria-expanded="isOpen(group.site, group.hosts.length)"
        @click="toggle(group.site)"
      >
        <PIcon name="chevron-right" :size="11" class="p-proxy-host__chevron" :class="{ 'is-open': isOpen(group.site, group.hosts.length) }" />
        <span class="p-proxy-host__dot" :class="{ 'is-in': group.in_scope }" />
        <span class="p-proxy-host__name">{{ group.site }} <small>· {{ group.hosts.length }}</small></span>
        <span class="p-proxy-nav__count">{{ group.count.toLocaleString() }}</span>
      </button>

      <template v-if="!grouped || isOpen(group.site, group.hosts.length)">
        <ContextMenu v-for="item in group.hosts" :key="item.host" :modal="false">
          <ContextMenuTrigger as-child>
            <button
              type="button"
              class="p-proxy-host"
              :class="{ 'is-active': active === item.host, 'is-child': grouped && group.hosts.length > 1 }"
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
      </template>
    </template>
  </div>
</template>

<style scoped src="./proxy-host-list.css"></style>

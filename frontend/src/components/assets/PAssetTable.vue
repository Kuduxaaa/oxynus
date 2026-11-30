<script setup lang="ts">
/**
 * The asset inventory as rows: type, value with its host, review state,
 * scope, sources, findings and when it was last seen. A click opens the
 * inspector; Ctrl/Cmd+click and Shift+click select rows for a bulk
 * review. Each row has a right-click menu (also Shift+F10) to open,
 * review, show its traffic, copy or delete it (confirmed in the row).
 */

import { ref } from 'vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import PRowConfirm from '@/components/molecules/PRowConfirm.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { AssetSummary } from '@/api/assetTypes'
import { onMenuKey } from '@/utils/menuKey'
import { assetMenu, type AssetAction } from '@/utils/menus/asset'
import { fmtRel } from '@/utils/time'

interface Props {
  assets:   AssetSummary[]
  openId:   number | null
  selected: Set<number>
}

const props = defineProps<Props>()

const emit = defineEmits<{
  open:   [asset: AssetSummary]
  pick:   [asset: AssetSummary, order: number[], shift: boolean]
  action: [asset: AssetSummary, action: AssetAction]
}>()

const confirming = ref<number | null>(null)

function click(asset: AssetSummary, event: MouseEvent): void {
  if (event.ctrlKey || event.metaKey || event.shiftKey) {
    emit('pick', asset, props.assets.map((item) => item.id), event.shiftKey)

    return
  }

  emit('open', asset)
}

function run(asset: AssetSummary, action: AssetAction): void {
  if (action === 'delete') {
    confirming.value = asset.id

    return
  }

  emit('action', asset, action)
}

function sources(asset: AssetSummary): string {
  return Object.keys(asset.sources).map((name) => name.replace('_', ' ')).join(', ') || asset.origin
}
</script>

<template>
  <div class="p-asset-table" role="grid" aria-label="Assets">
    <div class="p-asset-table__head" role="row">
      <span role="columnheader">Type</span>
      <span role="columnheader">Asset</span>
      <span role="columnheader">Review</span>
      <span role="columnheader">Scope</span>
      <span role="columnheader">Seen by</span>
      <span role="columnheader" class="is-end">Findings</span>
      <span role="columnheader" class="is-end">Last seen</span>
    </div>

    <div v-for="asset in assets" :key="asset.id" role="presentation">
      <PRowConfirm v-if="confirming === asset.id" :message="`Delete ${asset.value} with its evidence and history?`" :height="46" @keep="confirming = null" @confirm="confirming = null; emit('action', asset, 'delete')" />
      <ContextMenu v-else :modal="false">
        <ContextMenuTrigger as-child>
          <button
            type="button"
            role="row"
            class="p-asset-table__row"
            :class="{ 'is-open': asset.id === openId, 'is-picked': selected.has(asset.id), 'is-inactive': !asset.active }"
            :aria-selected="selected.size ? selected.has(asset.id) : undefined"
            @click="click(asset, $event)"
            @keydown="onMenuKey"
            @keydown.delete.prevent="confirming = asset.id"
          >
            <span role="gridcell" class="p-asset-table__type">{{ asset.type.replace('_', ' ') }}</span>
            <span role="gridcell" class="p-asset-table__value">
              <strong>{{ asset.value }}</strong>
              <small v-if="asset.host && asset.host !== asset.value">{{ asset.host }}</small>
            </span>
            <span role="gridcell"><span class="p-asset-table__review" :class="`is-${asset.review}`">{{ asset.review }}</span></span>
            <span role="gridcell" class="p-asset-table__scope" :class="`is-${asset.scope}`">{{ asset.scope === 'in' ? 'in scope' : asset.scope === 'out' ? 'out of scope' : 'unknown' }}</span>
            <span role="gridcell" class="p-asset-table__faint">{{ sources(asset) }}</span>
            <span role="gridcell" class="p-asset-table__num">{{ asset.finding_count || '—' }}</span>
            <span role="gridcell" class="p-asset-table__num p-asset-table__faint">{{ fmtRel(new Date(asset.last_seen_at)) }}</span>
          </button>
        </ContextMenuTrigger>
        <PObjectMenu :items="assetMenu(asset)" :label="asset.value" mono @pick="(action) => run(asset, action)" />
      </ContextMenu>
    </div>
  </div>
</template>

<style scoped src="./asset-table.css"></style>

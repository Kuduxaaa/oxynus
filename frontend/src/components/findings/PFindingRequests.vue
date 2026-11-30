<script setup lang="ts">
/**
 * Requests of the history linked to a finding as its evidence: request
 * line (credentials masked), status, the note and who linked it, with
 * the SHA-256 kept at linking and a warning when the stored request no
 * longer matches it. Open
 * one in HTTP history, copy its URL or unlink it (the request stays).
 * Every row has the same actions on right click and Shift+F10. Requests
 * are linked from the history row menu (Link to finding…) or by agents.
 */

import { ref, watch } from 'vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { findingsApi } from '@/api/resources'
import type { FindingRequestItem } from '@/api/types'
import { useOpenObject } from '@/composables/useOpenObject'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import type { Finding } from '@/types'
import { linkedRequestMenu, type LinkedRequestAction } from '@/utils/menus/finding'
import { onMenuKey } from '@/utils/menuKey'
import { maskUrl } from '@/utils/secrets'
import { fmtRel } from '@/utils/time'

interface Props {
  finding: Finding
}

const props = defineProps<Props>()

const ui = useUiStore()
const vaults = useVaultsStore()
const openObject = useOpenObject()

const rows = ref<FindingRequestItem[]>([])

watch(() => [props.finding.id, props.finding.updated_at?.getTime()], async () => {
  rows.value = vaults.activeId === null ? [] : await findingsApi.requests(vaults.activeId, props.finding.id).catch(() => [])
}, { immediate: true })

async function run(action: LinkedRequestAction, row: FindingRequestItem): Promise<void> {
  if (action === 'open') {
    openObject('flow', row.flow_id)
  } else if (action === 'copy') {
    try {
      await navigator.clipboard.writeText(maskUrl(row.url))
      ui.notify('URL copied')
    } catch (failure) {
      ui.fail(failure)
    }
  } else if (vaults.activeId !== null) {
    try {
      rows.value = await findingsApi.unlinkRequest(vaults.activeId, props.finding.id, row.flow_id)
      ui.notify('Request unlinked; it stays in the history')
    } catch (failure) {
      ui.fail(failure)
    }
  }
}
</script>

<template>
  <section v-if="rows.length" class="p-finding-requests" aria-label="Linked requests">
    <h3>Linked requests <span>{{ rows.length }}</span></h3>

    <ul>
      <li v-for="row in rows" :key="row.flow_id">
        <ContextMenu :modal="false">
          <ContextMenuTrigger as-child>
            <button type="button" class="p-finding-requests__row" @click="run('open', row)" @keydown="onMenuKey">
              <span class="p-finding-requests__method">{{ row.method }}</span>
              <span class="p-finding-requests__main">
                <span class="p-finding-requests__url">{{ maskUrl(row.url) }}</span>
                <span v-if="row.note" class="p-finding-requests__note">{{ row.note }}</span>
                <span v-if="row.intact === false" class="p-finding-requests__changed" role="note">The stored request no longer matches what was linked; link it again to accept the change.</span>
              </span>
              <span class="p-finding-requests__meta">
                <b>{{ row.status_code ?? '—' }}</b>
                <small :title="row.sha256 ? `SHA-256 ${row.sha256} when linked${row.app_version ? ` with Phantom ${row.app_version}` : ''}` : undefined">{{ row.actor === 'agent' ? 'agent' : 'you' }} · {{ row.linked_at ? fmtRel(new Date(row.linked_at)) : '' }}</small>
              </span>
            </button>
          </ContextMenuTrigger>

          <PObjectMenu :items="linkedRequestMenu()" :label="`${row.method} ${row.url}`" @pick="(action: LinkedRequestAction) => run(action, row)" />
        </ContextMenu>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.p-finding-requests h3 span {
  margin-left: 6px;
  font-weight: 400;
  color: var(--fg-faint);
}

.p-finding-requests ul {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-finding-requests__row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  width: 100%;
  padding: 8px;
  border: 0;
  border-radius: var(--r-2);
  background: transparent;
  font: inherit;
  text-align: left;
  color: var(--fg);
  cursor: pointer;
}

.p-finding-requests__row:hover,
.p-finding-requests__row:focus-visible,
.p-finding-requests__row[data-state='open'] {
  background: var(--hover);
}

.p-finding-requests__method {
  flex-shrink: 0;
  min-width: 44px;
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--fg-muted);
}

.p-finding-requests__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.p-finding-requests__url {
  font-family: var(--font-mono);
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.p-finding-requests__note {
  font-size: 12px;
  color: var(--fg-muted);
}

.p-finding-requests__changed {
  font-size: 12px;
  color: var(--err);
}

.p-finding-requests__meta {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-finding-requests__meta b {
  font-family: var(--font-mono);
  font-weight: 500;
  color: var(--fg);
}
</style>

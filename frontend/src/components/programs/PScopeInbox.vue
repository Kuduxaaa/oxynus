<script setup lang="ts">
/**
 * Scope changes not marked seen, from manual and scheduled refreshes:
 * which program, what was added, removed and changed, and whether a
 * widening change waits for adoption into its vault. Review opens the
 * program; Mark seen clears an item (a waiting change still waits).
 * Every row has the same actions on right click.
 */

import { onMounted, ref, watch } from 'vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { bountyApi } from '@/api/resources'
import type { InboxItem } from '@/api/bountyTypes'
import { useBountyStore } from '@/stores/bounty'
import { useUiStore } from '@/stores/ui'
import { inboxMenu, type InboxAction } from '@/utils/menus/program'
import { onMenuKey } from '@/utils/menuKey'
import { fmtRel } from '@/utils/time'

const emit = defineEmits<{ review: [programId: number] }>()

const bounty = useBountyStore()
const ui = useUiStore()

const items = ref<InboxItem[]>([])

async function load(): Promise<void> {
  items.value = await bountyApi.inbox().catch(() => [])
}

onMounted(load)

watch(() => bounty.programs.map((program) => `${program.id}:${program.scope_fetched_at}:${program.pending_review}`).join(','), () => void load())

async function seen(ids: number[]): Promise<void> {
  try {
    await bountyApi.markSeen(ids)
    items.value = items.value.filter((item) => !ids.includes(item.snapshot.id))
  } catch (failure) {
    ui.fail(failure)
  }
}

function counts(item: InboxItem): string {
  const diff = item.snapshot.diff

  if (!diff) return ''

  return [diff.added.length && `+${diff.added.length}`, diff.removed.length && `−${diff.removed.length}`, diff.changed.length && `~${diff.changed.length}`].filter(Boolean).join(' ')
}

function run(action: InboxAction, item: InboxItem): void {
  if (action === 'review') emit('review', item.program_id)
  else void seen([item.snapshot.id])
}
</script>

<template>
  <section v-if="items.length" class="p-inbox" aria-label="Scope changes">
    <header>
      <h2>Scope changes <span>{{ items.length }}</span></h2>
      <button type="button" @click="seen(items.map((item) => item.snapshot.id))">Mark all seen</button>
    </header>

    <ul>
      <li v-for="item in items" :key="item.snapshot.id">
        <ContextMenu :modal="false">
          <ContextMenuTrigger as-child>
            <button type="button" class="p-inbox__row" @click="run('review', item)" @keydown="onMenuKey">
              <strong>{{ item.program_name }}</strong>
              <code>{{ counts(item) }}</code>
              <span v-if="item.pending_review" class="p-inbox__tag">Waits for adoption</span>
              <span v-else-if="item.snapshot.widened" class="p-inbox__tag is-quiet">Widened</span>
              <small>{{ item.snapshot.fetched_at ? fmtRel(new Date(item.snapshot.fetched_at)) : '' }}</small>
            </button>
          </ContextMenuTrigger>
          <PObjectMenu :items="inboxMenu()" :label="item.program_name" @pick="(action: InboxAction) => run(action, item)" />
        </ContextMenu>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.p-inbox {
  margin-bottom: 22px;
  padding: 12px 14px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
}

.p-inbox header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.p-inbox h2 {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
}

.p-inbox h2 span {
  margin-left: 6px;
  font-weight: 400;
  color: var(--fg-faint);
}

.p-inbox header button {
  border: 0;
  background: transparent;
  font: inherit;
  font-size: 12px;
  color: var(--fg-muted);
  cursor: pointer;
}

.p-inbox ul {
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
}

.p-inbox__row {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 6px 8px;
  border: 0;
  border-radius: var(--r-2);
  background: transparent;
  font: inherit;
  font-size: 12.5px;
  text-align: left;
  color: var(--fg);
  cursor: pointer;
}

.p-inbox__row:hover,
.p-inbox__row:focus-visible,
.p-inbox__row[data-state='open'] {
  background: var(--hover);
}

.p-inbox__row strong {
  flex: 1;
  min-width: 0;
  font-weight: 500;
}

.p-inbox__row code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-muted);
}

.p-inbox__row small {
  width: 90px;
  text-align: right;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-inbox__tag {
  padding: 1px 8px;
  border-radius: var(--r-1);
  background: var(--accent-soft);
  font-size: 11px;
  color: var(--accent);
}

.p-inbox__tag.is-quiet {
  background: transparent;
  color: var(--fg-muted);
}
</style>

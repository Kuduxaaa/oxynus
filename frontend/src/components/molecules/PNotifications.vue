<script setup lang="ts">
/**
 * The rail's notifications: a bell with the unread count, opening a
 * list of what changed without the user looking (new findings and
 * regressions after scans, failed scans, scope changes of watched
 * programs, newly observed assets). Opening an item goes to its scan,
 * finding, program or assets in the right vault and marks it read.
 * Repeats within the hour show once with a count. Quiet hours (a pause,
 * or a daily window) hold new ones until they end.
 */

import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import PNotificationQuiet from './PNotificationQuiet.vue'
import type { IconName } from '@/components/icons/icon-paths'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import type { AppNotification } from '@/api/types'
import { useFindingsStore } from '@/stores/findings'
import { useNotificationsStore } from '@/stores/notifications'
import { useScansStore } from '@/stores/scans'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { fmtRel } from '@/utils/time'

const store = useNotificationsStore()
const findings = useFindingsStore()
const scans = useScansStore()
const ui = useUiStore()
const vaults = useVaultsStore()
const router = useRouter()

const open = ref<boolean>(false)

watch(open, (value) => {
  if (value) store.load().catch(ui.fail)
})

const ICON: Record<string, IconName> = {
  new_findings: 'finding',
  regression: 'finding',
  scan_failed: 'scan',
  scope_widened: 'target',
  scope_narrowed: 'target',
  new_assets: 'grid',
}

const label = computed<string>(() => (store.unread ? `Notifications, ${store.unread} unread` : 'Notifications'))

/**
 * Go where the notification points, in its vault, and mark it read.
 */
async function go(item: AppNotification): Promise<void> {
  open.value = false

  if (item.vault_id !== null && item.vault_id !== vaults.activeId) vaults.setActive(item.vault_id)

  const url = new URL(item.link ?? '/', window.location.origin)
  const finding = Number(url.searchParams.get('finding'))
  const scan = Number(url.searchParams.get('scan'))

  if (finding) findings.inspect(finding)
  if (scan) scans.open(scan).catch(ui.fail)

  await router.push(url.pathname)
  await store.markRead([item.id]).catch(ui.fail)
}
</script>

<template>
  <Popover v-model:open="open">
    <PopoverTrigger as-child>
      <button type="button" class="p-bell" :aria-label="label" :title="label">
        <PIcon name="bell" :size="18" />
        <span v-if="store.unread" class="p-bell__count" aria-hidden="true">{{ store.unread > 99 ? '99+' : store.unread }}</span>
      </button>
    </PopoverTrigger>
    <PopoverContent side="right" align="end" class="p-notes">
      <header>
        <strong>Notifications</strong>
        <button v-if="store.unread" type="button" class="p-notes__all" @click="store.markRead().catch(ui.fail)">Mark all read</button>
      </header>
      <p v-if="!store.items.length && !store.loading" class="p-notes__empty">Nothing yet. Scans, watched programs and the asset sync report changes here.</p>
      <ul v-else>
        <li v-for="item in store.items" :key="item.id">
          <button type="button" class="p-notes__row" :class="{ 'is-unread': !item.read_at, [`is-${item.kind}`]: true }" @click="go(item)">
            <PIcon :name="ICON[item.kind] ?? 'dot'" :size="13" />
            <span>
              <strong>{{ item.title }}<em v-if="item.count > 1"> ×{{ item.count }}</em></strong>
              <small v-if="item.body">{{ item.body }}</small>
              <time :datetime="item.updated_at ?? undefined">{{ item.updated_at ? fmtRel(new Date(item.updated_at)) : '' }}</time>
            </span>
          </button>
        </li>
      </ul>
      <PNotificationQuiet />
    </PopoverContent>
  </Popover>
</template>

<style scoped>
.p-bell {
  position: relative;
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border: 0;
  border-radius: var(--r-2);
  background: transparent;
  color: var(--fg-muted);
  cursor: pointer;
}

.p-bell:hover,
.p-bell[data-state='open'] {
  background: var(--hover);
  color: var(--fg);
}

.p-bell:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 1px;
}

.p-bell__count {
  position: absolute;
  top: 4px;
  right: 3px;
  min-width: 15px;
  height: 15px;
  padding: 0 3px;
  border-radius: 8px;
  background: var(--accent);
  color: var(--accent-fg, #fff);
  font: 600 9.5px/15px var(--font-mono);
  text-align: center;
}

:global(.p-notes) {
  width: 360px;
  padding: 0;
  max-height: min(70vh, 520px);
  overflow: auto;
}

.p-notes header {
  position: sticky;
  top: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-bottom: 1px solid var(--line);
  background: inherit;
  font-size: 12.5px;
}

.p-notes__all {
  border: 0;
  background: none;
  color: var(--fg-muted);
  font-size: 12px;
  cursor: pointer;
}

.p-notes__all:hover {
  color: var(--fg);
}

.p-notes__empty {
  margin: 0;
  padding: 18px 14px;
  font-size: 12px;
  color: var(--fg-muted);
}

.p-notes ul {
  margin: 0;
  padding: 4px;
  list-style: none;
}

.p-notes__row {
  display: flex;
  gap: 10px;
  width: 100%;
  padding: 8px;
  border: 0;
  border-radius: var(--r-2);
  background: none;
  color: var(--fg-muted);
  text-align: left;
  cursor: pointer;
}

.p-notes__row:hover,
.p-notes__row:focus-visible {
  background: var(--hover);
  outline: none;
}

.p-notes__row :deep(svg) {
  flex: none;
  margin-top: 2px;
}

.p-notes__row span {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.p-notes__row strong {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg-muted);
}

.p-notes__row.is-unread strong {
  font-weight: 600;
  color: var(--fg);
}

.p-notes__row em {
  font-style: normal;
  color: var(--fg-faint);
}

.p-notes__row small {
  font-size: 11.5px;
  line-height: 1.4;
}

.p-notes__row time {
  font-size: 10.5px;
  color: var(--fg-faint);
}

.p-notes__row.is-regression :deep(svg),
.p-notes__row.is-scan_failed :deep(svg) {
  color: var(--err);
}

@media (max-width: 639.98px) {
  :global(.p-notes) {
    width: calc(100vw - 24px);
  }
}
</style>

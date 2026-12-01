<script setup lang="ts">
/**
 * Programs: researcher accounts on bug bounty platforms and the programs
 * they can see. Accounts in the sidebar with their status (right click:
 * sync, check, replace token, remove), then quick views (all, watched,
 * with a vault, reported to). Above the table, search and filter chips
 * for submissions, rewards, visibility and the platform's badges. The directory is a sortable table read a page at a time (pages
 * already seen show at once), with scope changes not yet seen above it;
 * pick programs to watch them or import them as vaults, or open one for
 * its policy, scope snapshots and differences. A program listing is not
 * permission to test: the vault's scope and the program's rules are.
 */

import PTableStatus from '@/components/table/PTableStatus.vue'
import { computed, onMounted, ref, watch } from 'vue'
import { watchDebounced } from '@vueuse/core'
import { useRouter } from 'vue-router'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PProgramConnect from '@/components/programs/PProgramConnect.vue'
import PProgramDetail from '@/components/programs/PProgramDetail.vue'
import PScopeInbox from '@/components/programs/PScopeInbox.vue'
import PProgramTable from '@/components/programs/PProgramTable.vue'
import PProgramBulk from '@/components/programs/PProgramBulk.vue'
import PProgramFilters from '@/components/programs/PProgramFilters.vue'
import PProgramSavedViews from '@/components/programs/PProgramSavedViews.vue'
import PSyncRuns from '@/components/programs/PSyncRuns.vue'
import PEngagementForm from '@/components/programs/PEngagementForm.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PExternalReports from '@/components/programs/PExternalReports.vue'
import PResearchOverview from '@/components/programs/PResearchOverview.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import { bountyApi } from '@/api/resources'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { BountyAccount, BountyProgram, DirectoryQuery, ProgramSort } from '@/api/bountyTypes'
import { useBountyStore } from '@/stores/bounty'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { ACCOUNT_STATUS } from '@/utils/bounty'
import { EMPTY_FILTERS, VIEWS, toQuery, type ProgramFilters, type ProgramView, fromQuery } from '@/utils/programFilters'
import { accountMenu, type AccountAction, type ProgramAction } from '@/utils/menus/program'
import { onMenuKey } from '@/utils/menuKey'
import { fmtRel } from '@/utils/time'

const PAGE_SIZES = [25, 50, 100] as const

const bounty = useBountyStore()
const ui = useUiStore()
const vaults = useVaultsStore()
const router = useRouter()

const filters = ref<ProgramFilters>({ ...EMPTY_FILTERS })
const sort = ref<ProgramSort>('name')
const order = ref<'asc' | 'desc'>('asc')
const pageSize = ref<number>(50)
const pageIndex = ref<number>(0)
const selected = ref<Map<number, BountyProgram>>(new Map())
const connectOpen = ref<boolean>(false)
const tokenFor = ref<BountyAccount | null>(null)
const runsFor = ref<BountyAccount | null>(null)
const engagementOpen = ref<boolean>(false)
const detailId = ref<number | null>(null)
const removing = ref<number | null>(null)
const section = ref<'programs' | 'research' | 'reports'>('programs')
const reportsVersion = ref<number>(0)

const SECTIONS = [{ value: 'programs', label: 'Programs' }, { value: 'research', label: 'Research' }, { value: 'reports', label: 'My reports' }]

const query = computed<DirectoryQuery>(() => ({
  ...toQuery(filters.value),
  sort:   sort.value,
  order:  order.value,
  limit:  pageSize.value,
  offset: pageIndex.value * pageSize.value,
}))

/**
 * Apply a saved view: its filters, sort and search, from the first page.
 */
function applyView(saved: DirectoryQuery): void {
  filters.value = fromQuery(saved)
  sort.value = saved.sort ?? 'name'
  order.value = saved.order ?? 'asc'
  pageIndex.value = 0
}

const pageCount = computed<number>(() => Math.max(1, Math.ceil(bounty.total / pageSize.value)))
const firstRow = computed<number>(() => (bounty.total ? pageIndex.value * pageSize.value + 1 : 0))
const lastRow = computed<number>(() => Math.min(bounty.total, (pageIndex.value + 1) * pageSize.value))
const picked = computed<BountyProgram[]>(() => [...selected.value.values()])
const pickedIds = computed<Set<number>>(() => new Set(selected.value.keys()))
const sizeOptions = PAGE_SIZES.map((size) => ({ value: String(size), label: `${size} rows` }))
const sizeValue = computed<string>({ get: () => String(pageSize.value), set: (value) => (pageSize.value = Number(value)) })

/**
 * Sort by a column; the same column again reverses. Numbers start with
 * the largest, names with A.
 */
function sortBy(column: ProgramSort): void {
  if (sort.value === column) {
    order.value = order.value === 'asc' ? 'desc' : 'asc'
  } else {
    sort.value = column
    order.value = column === 'name' ? 'asc' : 'desc'
  }
}

const summary = computed<string>(() => (bounty.total ? `${firstRow.value}–${lastRow.value} of ${bounty.total}` : ''))

function setView(view: ProgramView): void {
  filters.value = { ...filters.value, view }
}

function pick(program: BountyProgram, on: boolean): void {
  const next = new Map(selected.value)

  if (on) next.set(program.id, program)
  else next.delete(program.id)

  selected.value = next
}

function pickPage(on: boolean): void {
  const next = new Map(selected.value)

  for (const program of bounty.programs) {
    if (on) next.set(program.id, program)
    else next.delete(program.id)
  }

  selected.value = next
}

function afterBulk(): void {
  selected.value = new Map()
  void bounty.loadDirectory(query.value, true).catch(ui.fail)
}

onMounted(() => void bounty.load(query.value).catch(ui.fail))

watch(filters, () => (pageIndex.value = 0), { deep: true })
watch([sort, order, pageSize], () => (pageIndex.value = 0))
watchDebounced(query, () => void bounty.loadDirectory(query.value).catch(ui.fail), { debounce: 150, deep: true })

/**
 * Whether any connected account is syncing its programs.
 */
const syncingAny = computed<boolean>(() => bounty.accounts.some((account) => bounty.busy.has(`account:${account.id}`)))

async function accountAction(action: AccountAction, account: BountyAccount): Promise<void> {
  try {
    if (action === 'sync') {
      const result = await bounty.sync(account.id, query.value)

      ui.notify(`${account.label}: ${result.added} new, ${result.updated} updated${result.unlisted ? `, ${result.unlisted} no longer listed` : ''}`)
    } else if (action === 'reports') {
      const result = await bountyApi.syncReports(account.id)

      reportsVersion.value += 1
      ui.notify(`${account.label}: ${result.total} reports, ${result.added} new, ${result.state_changes} changed state`)
    } else if (action === 'check') {
      const checked = await bounty.check(account.id)

      ui.notify(`${checked.label}: ${ACCOUNT_STATUS[checked.status]}`)
    } else if (action === 'token') {
      tokenFor.value = account
    } else if (action === 'runs') {
      runsFor.value = account
    } else {
      removing.value = account.id
    }
  } catch (failure) {
    ui.fail(failure)
  }
}

async function remove(account: BountyAccount): Promise<void> {
  try {
    await bounty.disconnect(account.id, query.value)
    ui.notify(`Removed ${account.label}; vaults made from its programs stay`)
  } catch (failure) {
    ui.fail(failure)
  } finally {
    removing.value = null
  }
}

async function programAction(action: ProgramAction, program: BountyProgram): Promise<void> {
  try {
    if (action === 'open') {
      detailId.value = program.id
    } else if (action === 'refresh') {
      detailId.value = program.id
    } else if (action === 'watch' || action === 'unwatch') {
      await bounty.watch(program, action === 'watch')
    } else if (action === 'provider') {
      window.open(program.url, '_blank', 'noopener,noreferrer')
    } else if (action === 'vault' && program.vault_id !== null) {
      vaults.setActive(program.vault_id)
      void router.push('/')
    } else if (action === 'copy') {
      await navigator.clipboard.writeText(program.url)
      ui.notify('Program link copied')
    }
  } catch (failure) {
    ui.fail(failure)
  }
}
</script>

<template>
  <PSecondaryNav title="Accounts" :footer="`${bounty.total} programs`">
    <ul class="p-programs__accounts" aria-label="Bounty accounts">
      <li v-for="account in bounty.accounts" :key="account.id">
        <ContextMenu :modal="false">
          <ContextMenuTrigger as-child>
            <div class="p-programs__account" tabindex="0" @keydown="onMenuKey">
              <span class="p-programs__status" :class="`is-${account.status}`" :title="account.status_message ?? ACCOUNT_STATUS[account.status]" />
              <span class="p-programs__account-main">
                <strong>{{ account.label }}</strong>
                <small>{{ account.username }} · {{ ACCOUNT_STATUS[account.status] }}<template v-if="account.synced_at"> · synced {{ fmtRel(new Date(account.synced_at)) }}</template></small>
              </span>
              <button type="button" class="p-programs__sync" :class="{ 'is-spinning': bounty.busy.has(`account:${account.id}`) }" :disabled="bounty.busy.has(`account:${account.id}`)" :aria-label="`Sync ${account.label}`" title="Sync programs" @click="accountAction('sync', account)">
                <PIcon name="refresh" :size="12" />
              </button>
            </div>
          </ContextMenuTrigger>
          <PObjectMenu :items="accountMenu(account)" :label="account.label" @pick="(action: AccountAction) => accountAction(action, account)" />
        </ContextMenu>

        <div v-if="removing === account.id" class="p-programs__confirm" @keydown.esc="removing = null">
          <span>Remove {{ account.label }}, its token and programs?</span>
          <button type="button" @click="removing = null">Keep</button>
          <button type="button" class="is-danger" @click="remove(account)">Remove</button>
        </div>
      </li>
    </ul>

    <PButton class="p-programs__connect" variant="ghost" size="sm" @click="connectOpen = true">
      <template #icon><PIcon name="plus" :size="12" /></template>
      Connect an account
    </PButton>
    <PButton class="p-programs__connect" variant="ghost" size="sm" @click="engagementOpen = true">
      <template #icon><PIcon name="shield" :size="12" /></template>
      Add a private engagement
    </PButton>

    <nav class="p-programs__views" aria-label="Program views">
      <button
        v-for="view in VIEWS"
        :key="view.id"
        type="button"
        class="p-programs__view"
        :class="{ 'is-active': filters.view === view.id }"
        :aria-current="filters.view === view.id ? 'true' : undefined"
        @click="setView(view.id)"
      >
        <PIcon :name="view.icon" :size="13" />
        {{ view.label }}
      </button>
    </nav>
  </PSecondaryNav>

  <PMainPanel>
    <div class="p-programs">
      <header class="p-programs__head">
        <div class="p-programs__title">
          <h1>Programs</h1>
          <p>Bug bounty programs your accounts can see. Phantom only reads; a listing is not permission to test.</p>
        </div>
        <PSegmented v-model="section" :options="SECTIONS" label="Section" />
      </header>

      <PExternalReports v-if="section === 'reports'" :version="reportsVersion" />

      <PResearchOverview v-else-if="section === 'research'" @open="(id) => (detailId = id)" />

      <template v-else>
        <PScopeInbox v-if="bounty.connected" @review="(id) => (detailId = id)" />

        <PEmptyTorii
          v-if="!bounty.loading && !bounty.connected"
          title="No platform account connected"
          hint="Connect your HackerOne or Bugcrowd researcher account to list the programs you can see, read their scopes, and make a vault from one. Phantom only reads; it never submits."
        >
          <template #action>
            <PButton variant="accent" @click="connectOpen = true">Connect an account</PButton>
          </template>
        </PEmptyTorii>

        <template v-else>
          <PProgramFilters v-model="filters" :summary="summary" :refreshing="bounty.refreshing">
            <template #views>
              <PProgramSavedViews :current="query" @apply="applyView" />
            </template>
          </PProgramFilters>

          <PProgramBulk v-if="picked.length" :programs="picked" @clear="selected = new Map()" @done="afterBulk" />

          <PEmptyTorii v-if="!bounty.programs.length && syncingAny" title="Syncing programs…" hint="Reading the programs your account can see. A few hundred take a little while; they appear here when it finishes." />

          <PTableStatus
            v-else
            :loading="bounty.loading"
            :count="bounty.programs.length"
            :error="bounty.error"
            empty-title="No programs match"
            empty-hint="Sync an account, clear the search, or widen the filters."
            @retry="bounty.loadDirectory(query, true).catch(ui.fail)"
          >
            <PProgramTable
              :programs="bounty.programs"
              :sort="sort"
              :order="order"
              :selected="pickedIds"
              :busy="bounty.loading"
              @sort="sortBy"
              @open="(program) => (detailId = program.id)"
              @pick="pick"
              @all="pickPage"
              @action="programAction"
            />

            <nav class="p-programs__pager" aria-label="Pages">
              <PSelect v-model="sizeValue" :options="sizeOptions" size="sm" label="Programs per page" />
              <span class="p-programs__spacer" />
              <span>Page {{ pageIndex + 1 }} of {{ pageCount }}</span>
              <PButton variant="ghost" size="sm" :disabled="pageIndex === 0" aria-label="First page" @click="pageIndex = 0">«</PButton>
              <PButton variant="ghost" size="sm" :disabled="pageIndex === 0" @click="pageIndex -= 1">Previous</PButton>
              <PButton variant="ghost" size="sm" :disabled="pageIndex + 1 >= pageCount" @click="pageIndex += 1">Next</PButton>
              <PButton variant="ghost" size="sm" :disabled="pageIndex + 1 >= pageCount" aria-label="Last page" @click="pageIndex = pageCount - 1">»</PButton>
            </nav>
          </PTableStatus>
        </template>
      </template>
    </div>
  </PMainPanel>

  <PProgramConnect v-model:open="connectOpen" @connected="(account) => accountAction('sync', account)" />
  <PProgramConnect :open="tokenFor !== null" :account="tokenFor" @update:open="(value) => !value && (tokenFor = null)" />
  <PEngagementForm v-model:open="engagementOpen" @saved="(program) => { bounty.invalidate(); void bounty.loadDirectory(query, true).catch(ui.fail); void bounty.loadAccounts(); detailId = program.id }" />
  <PSyncRuns v-if="runsFor" :open="true" :account="runsFor" @update:open="(value) => !value && (runsFor = null)" />
  <PProgramDetail :open="detailId !== null" :program-id="detailId" @update:open="(value) => !value && (detailId = null)" />
</template>

<style scoped src="./programs.css"></style>

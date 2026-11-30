<script setup lang="ts">
/**
 * Programs: researcher accounts on bug bounty platforms and the programs
 * they can see. Accounts in the sidebar with their status (right click:
 * sync, check, replace token, remove); filters for submissions, rewards
 * and watched programs. The directory lists each program's states as
 * the platform states them, with scope changes not yet seen above it
 * (watched programs are refreshed on a schedule); open one for its
 * policy, scope snapshots and
 * differences, and to make a vault from its scope. A program listing is
 * not permission to test: the vault's scope and the program's rules are.
 */

import { computed, onMounted, ref } from 'vue'
import { watchDebounced } from '@vueuse/core'
import { useRouter } from 'vue-router'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import PFilterGroup from '@/components/molecules/PFilterGroup.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PProgramConnect from '@/components/programs/PProgramConnect.vue'
import PProgramDetail from '@/components/programs/PProgramDetail.vue'
import PScopeInbox from '@/components/programs/PScopeInbox.vue'
import PExternalReports from '@/components/programs/PExternalReports.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import { bountyApi } from '@/api/resources'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { BountyAccount, BountyProgram, ProgramQuery } from '@/api/bountyTypes'
import { useBountyStore } from '@/stores/bounty'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { ACCOUNT_STATUS, SUBMISSIONS, VISIBILITY, bountyLabel } from '@/utils/bounty'
import { accountMenu, programMenu, type AccountAction, type ProgramAction } from '@/utils/menus/program'
import { onMenuKey } from '@/utils/menuKey'
import { fmtRel } from '@/utils/time'

const SUBMISSION_OPTIONS = ['all', 'open', 'paused', 'closed'] as const
const REWARD_OPTIONS = ['all', 'bounty', 'no bounty'] as const
const WATCH_OPTIONS = ['all', 'watched'] as const

const bounty = useBountyStore()
const ui = useUiStore()
const vaults = useVaultsStore()
const router = useRouter()

const search = ref<string>('')
const submissions = ref<string>('all')
const rewards = ref<string>('all')
const watching = ref<string>('all')
const connectOpen = ref<boolean>(false)
const tokenFor = ref<BountyAccount | null>(null)
const detailId = ref<number | null>(null)
const removing = ref<number | null>(null)
const section = ref<'programs' | 'reports'>('programs')
const reportsVersion = ref<number>(0)

const SECTIONS = [{ value: 'programs', label: 'Programs' }, { value: 'reports', label: 'My reports' }]

const query = computed<ProgramQuery>(() => ({
  search:      search.value.trim() || undefined,
  submissions: submissions.value === 'all' ? undefined : submissions.value,
  bounties:    rewards.value === 'all' ? undefined : rewards.value === 'bounty',
  watched:     watching.value === 'watched' ? true : undefined,
}))

onMounted(() => void bounty.load(query.value).catch(ui.fail))

watchDebounced(query, () => void bounty.loadPrograms(query.value).catch(ui.fail), { debounce: 200, deep: true })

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
  <PSecondaryNav title="Accounts" :footer="`${bounty.programs.length} programs`">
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
              <button type="button" class="p-programs__sync" :disabled="bounty.busy.has(`account:${account.id}`)" :aria-label="`Sync ${account.label}`" title="Sync programs" @click="accountAction('sync', account)">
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
      Connect HackerOne
    </PButton>

    <PFilterGroup v-model="submissions" label="Submissions" :options="SUBMISSION_OPTIONS" />
    <PFilterGroup v-model="rewards" label="Rewards" :options="REWARD_OPTIONS" />
    <PFilterGroup v-model="watching" label="Watching" :options="WATCH_OPTIONS" />
  </PSecondaryNav>

  <PMainPanel>
    <div class="p-programs p-page">
      <div class="p-page__head p-page__head--rule">
        <header class="p-programs__head">
          <div>
            <span class="p-programs__eyebrow">Bug bounty</span>
            <h1>Programs</h1>
          </div>
          <PSegmented v-model="section" :options="SECTIONS" label="Section" />
          <label class="p-programs__search">
            <PIcon name="search" :size="13" />
            <input v-model="search" type="search" placeholder="Search name or handle" aria-label="Search programs" />
          </label>
        </header>
      </div>

      <div class="p-page__body">
        <PExternalReports v-if="section === 'reports'" :version="reportsVersion" />

        <template v-else>
        <PScopeInbox v-if="bounty.connected" @review="(id) => (detailId = id)" />

        <PEmptyTorii
          v-if="!bounty.loading && !bounty.connected"
          title="No platform account connected"
          hint="Connect your HackerOne researcher account to list the programs you can see, read their scopes, and make a vault from one. Phantom only reads; it never submits."
        >
          <template #action>
            <PButton variant="accent" @click="connectOpen = true">Connect HackerOne</PButton>
          </template>
        </PEmptyTorii>

        <PEmptyTorii v-else-if="!bounty.programs.length && syncingAny" title="Syncing programs…" hint="Reading the programs your account can see. A few hundred take a little while; they appear here when it finishes." />

        <PEmptyTorii v-else-if="!bounty.loading && !bounty.programs.length" title="No programs" hint="Sync an account, or widen the filters." />

        <ul v-else class="p-programs__list" aria-label="Programs">
          <li v-for="program in bounty.programs" :key="program.id">
            <ContextMenu :modal="false">
              <ContextMenuTrigger as-child>
                <button type="button" class="p-programs__row" :class="{ 'is-unlisted': !program.listed }" @click="detailId = program.id" @keydown="onMenuKey">
                  <PIcon v-if="program.watched" name="star" :size="12" class="p-programs__star" />
                  <span class="p-programs__name">
                    <strong>{{ program.name }}</strong>
                    <small>{{ program.handle }} · {{ VISIBILITY[program.visibility] }}<template v-if="!program.listed"> · no longer listed</template></small>
                  </span>
                  <span class="p-programs__chip" :class="`is-${program.submissions}`">{{ SUBMISSIONS[program.submissions] }}</span>
                  <span class="p-programs__meta">{{ bountyLabel(program.offers_bounties) }}</span>
                  <span class="p-programs__meta">{{ program.scope_items ? `${program.scope_items} scope items` : 'Scope not read' }}</span>
                  <span v-if="program.pending_review" class="p-programs__chip is-review">Review scope</span>
                  <span v-else-if="program.vault_id" class="p-programs__chip is-vault">Vault</span>
                </button>
              </ContextMenuTrigger>
              <PObjectMenu :items="programMenu(program)" :label="program.name" @pick="(action: ProgramAction) => programAction(action, program)" />
            </ContextMenu>
          </li>
        </ul>
        </template>
      </div>
    </div>
  </PMainPanel>

  <PProgramConnect v-model:open="connectOpen" @connected="(account) => accountAction('sync', account)" />
  <PProgramConnect :open="tokenFor !== null" :account="tokenFor" @update:open="(value) => !value && (tokenFor = null)" />
  <PProgramDetail :open="detailId !== null" :program-id="detailId" @update:open="(value) => !value && (detailId = null)" />
</template>

<style scoped src="./programs.css"></style>

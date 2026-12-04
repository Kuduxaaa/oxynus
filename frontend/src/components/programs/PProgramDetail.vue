<script setup lang="ts">
/**
 * One program: its states (submissions, visibility, bounty) as the
 * platform states them, your private notes, the policy with its earlier
 * versions, and the scope snapshots. Refresh
 * fetches the scope again; a change makes a new snapshot with what
 * changed. With a linked vault, a narrowing change was applied at once
 * and a widening one waits here for Adopt. Without one, Create vault
 * asks you to confirm you read the rules and may test the listed scope.
 * The policy is the platform's text, shown as data.
 */

import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PButton from '@/components/atoms/PButton.vue'
import PEngagementForm from '@/components/programs/PEngagementForm.vue'
import PProgramDashboard from '@/components/programs/PProgramDashboard.vue'
import PProgramWeaknesses from '@/components/programs/PProgramWeaknesses.vue'
import PProgramNotes from '@/components/programs/PProgramNotes.vue'
import PProgramPolicy from '@/components/programs/PProgramPolicy.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import { bountyApi } from '@/api/resources'
import type { BountyProgramDetail, ScopeSnapshot } from '@/api/bountyTypes'
import { useBountyStore } from '@/stores/bounty'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { SUBMISSIONS, VISIBILITY, bountyLabel, PROVIDER_LABEL } from '@/utils/bounty'
import { fmtRel } from '@/utils/time'
import PScopeSnapshot from './PScopeSnapshot.vue'

interface Props {
  open:      boolean
  programId: number | null
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean] }>()


const bounty = useBountyStore()
const ui = useUiStore()
const vaults = useVaultsStore()
const router = useRouter()

const program = ref<BountyProgramDetail | null>(null)
const snapshots = ref<ScopeSnapshot[]>([])
const shown = ref<number>(0)
const working = ref<string>('')
const editing = ref<boolean>(false)

const authorization = computed(() => (program.value?.provider === 'manual' ? (program.value.raw?.authorization ?? null) as { granted_by: string; reference?: string | null; starts_on?: string | null; ends_on?: string | null } | null : null))
const confirmed = ref<boolean>(false)

const latest = computed<ScopeSnapshot | null>(() => snapshots.value[0] ?? null)
const current = computed<ScopeSnapshot | null>(() => snapshots.value[shown.value] ?? null)
const pending = computed<boolean>(() => Boolean(program.value?.vault_id && latest.value?.widened && !latest.value.adopted_at))

async function load(): Promise<void> {
  if (props.programId === null) return

  const [detail, rows] = await Promise.all([bountyApi.program(props.programId), bountyApi.snapshots(props.programId)])

  program.value = detail
  snapshots.value = rows
  shown.value = 0
  bounty.upsertProgram(detail)
}

watch(() => [props.open, props.programId], () => {
  confirmed.value = false

  if (props.open) void load().catch(ui.fail)
}, { immediate: true })

async function run(name: string, action: () => Promise<unknown>, message: string): Promise<void> {
  working.value = name

  try {
    await action()
    await load()
    ui.notify(message)
  } catch (failure) {
    ui.fail(failure)
  } finally {
    working.value = ''
  }
}

function refresh(): Promise<void> {
  return run('refresh', () => bountyApi.refresh(props.programId!), 'Scope refreshed')
}

function adopt(): Promise<void> {
  return run('adopt', () => bountyApi.adopt(props.programId!, latest.value!.id), 'Scope change adopted into the vault')
}

function createVault(): Promise<void> {
  return run('vault', async () => {
    const linked = await bountyApi.createVault(props.programId!, { confirm: true })

    await vaults.load()

    if (linked.vault_id !== null) vaults.setActive(linked.vault_id)
  }, 'Vault created from the program scope')
}

function openVault(): void {
  if (program.value?.vault_id) {
    vaults.setActive(program.value.vault_id)
    void router.push('/')
  }
}
</script>

<template>
  <PComposer :open="open" :title="program?.name ?? 'Program'" icon="shield" size="lg" :description="program ? `${program.provider} · ${program.handle}` : ''" @update:open="(value) => emit('update:open', value)">
    <div v-if="program" class="p-program">
      <dl class="p-program__facts">
        <div><dt>Submissions</dt><dd :class="`is-${program.submissions}`">{{ SUBMISSIONS[program.submissions] }}</dd></div>
        <div><dt>Visibility</dt><dd>{{ VISIBILITY[program.visibility] }}</dd></div>
        <div><dt>Rewards</dt><dd>{{ bountyLabel(program.offers_bounties) }}<template v-if="program.currency"> · {{ program.currency.toUpperCase() }}</template></dd></div>
        <div><dt>Scope</dt><dd>{{ program.scope_items }} items<template v-if="program.scope_fetched_at"> · {{ fmtRel(new Date(program.scope_fetched_at)) }}</template></dd></div>
        <div v-if="authorization"><dt>Authorized by</dt><dd>{{ authorization.granted_by }}<template v-if="authorization.reference"> · {{ authorization.reference }}</template></dd></div>
        <div v-if="authorization && (authorization.starts_on || authorization.ends_on)"><dt>Window</dt><dd>{{ authorization.starts_on ?? '…' }} to {{ authorization.ends_on ?? '…' }}</dd></div>
      </dl>

      <PProgramDashboard :program-id="program.id" :version="snapshots.length" />

      <div class="p-program__actions">
        <PButton v-if="program.provider === 'manual'" variant="secondary" size="sm" @click="editing = true">Edit engagement</PButton>
        <PButton v-else variant="secondary" size="sm" :disabled="Boolean(working)" @click="refresh">{{ working === 'refresh' ? 'Refreshing…' : 'Refresh scope' }}</PButton>
        <PButton v-if="program.vault_id" variant="ghost" size="sm" @click="openVault">Open vault</PButton>
        <a v-if="program.provider !== 'manual' || program.raw?.source" class="p-program__link" :href="program.url" target="_blank" rel="noopener noreferrer">{{ program.provider === 'manual' ? 'Open source' : `Open on ${PROVIDER_LABEL[program.provider] ?? program.provider}` }}</a>
      </div>

      <PEngagementForm v-if="program.provider === 'manual'" v-model:open="editing" :program="program" @saved="() => load()" />

      <p v-if="!program.listed" class="p-program__note">The account no longer lists this program; it may have closed or your access changed.</p>

      <section v-if="pending" class="p-program__review" aria-label="Scope change to review">
        <strong>A widening change waits for your review.</strong>
        <p>The vault keeps its current scope until you adopt this snapshot. Read what was added below first.</p>
        <PButton variant="accent" size="sm" :disabled="Boolean(working)" @click="adopt">Adopt into the vault</PButton>
      </section>

      <section v-if="!program.vault_id && latest" class="p-program__create" aria-label="Create a vault">
        <label>
          <input v-model="confirmed" type="checkbox" />
          I have read this program's rules and I am authorised to test the scope it lists.
        </label>
        <PButton variant="accent" size="sm" :disabled="!confirmed || Boolean(working)" @click="createVault">Create vault from this scope</PButton>
      </section>

      <p v-if="!latest" class="p-program__note">No scope fetched yet. Refresh scope to read it from the platform.</p>

      <PProgramWeaknesses :program="program" />

      <PProgramNotes :program-id="program.id" :notes="program.notes" @saved="(notes) => program && (program.notes = notes)" />

      <section v-if="current">
        <header class="p-program__head">
          <h3>Scope</h3>
          <select v-if="snapshots.length > 1" v-model.number="shown" aria-label="Snapshot">
            <option v-for="(item, index) in snapshots" :key="item.id" :value="index">{{ index === 0 ? 'Latest' : 'Earlier' }} · {{ item.fetched_at ? new Date(item.fetched_at).toLocaleString() : '' }}{{ item.adopted_at ? ' · adopted' : '' }}</option>
          </select>
        </header>
        <PScopeSnapshot :snapshot="current" />
      </section>

      <PProgramPolicy :program-id="program.id" :policy="program.policy" />
    </div>
  </PComposer>
</template>

<style scoped>
.p-program {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.p-program__facts {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin: 0;
}

.p-program__facts dt {
  font-size: 11px;
  color: var(--fg-faint);
}

.p-program__facts dd {
  margin: 4px 0 0;
  font-size: 14px;
  font-weight: 600;
}

.p-program__facts dd.is-open {
  color: var(--ok, var(--accent));
}

.p-program__facts dd.is-closed {
  color: var(--err);
}

.p-program__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-program__link {
  margin-left: auto;
  font-size: 12.5px;
  color: var(--accent);
}

.p-program__note {
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-program__review,
.p-program__create {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  padding: 12px 14px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  font-size: 12.5px;
}

.p-program__review {
  box-shadow: inset 2px 0 0 var(--accent);
}

.p-program__review p {
  margin: 0;
  color: var(--fg-muted);
}

.p-program__create label {
  display: flex;
  gap: 8px;
  line-height: 1.5;
}

.p-program__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.p-program__head select {
  height: 28px;
  border: 0;
  border-radius: var(--r-1);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font: inherit;
  font-size: 12px;
  color: var(--fg);
}

.p-program h3 {
  margin: 0 0 10px;
  font-size: 13px;
  font-weight: 600;
}

@media (max-width: 639.98px) {
  .p-program__facts {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>

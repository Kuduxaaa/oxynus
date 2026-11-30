<script setup lang="ts">
/**
 * Actions on the programs picked in the directory: watch or unwatch
 * them, or import them as vaults. Importing asks once that you have read
 * the rules of every picked program and may test their scope; each
 * program's scope is read first when it never was, then its vault is
 * made from that snapshot. Programs that already have a vault, or whose
 * scope lists no web destination, are skipped with the reason.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import { bountyApi } from '@/api/resources'
import type { BountyProgram } from '@/api/bountyTypes'
import { useBountyStore } from '@/stores/bounty'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

const props = defineProps<{ programs: BountyProgram[] }>()

const emit = defineEmits<{ clear: []; done: [] }>()

const bounty = useBountyStore()
const ui = useUiStore()
const vaults = useVaultsStore()

const confirming = ref<boolean>(false)
const agreed = ref<boolean>(false)
const running = ref<boolean>(false)
const progress = ref<number>(0)
const skipped = ref<{ name: string; reason: string }[]>([])

const importable = computed<BountyProgram[]>(() => props.programs.filter((program) => program.vault_id === null))

async function watchAll(watched: boolean): Promise<void> {
  try {
    for (const program of props.programs.filter((item) => item.watched !== watched)) {
      await bounty.watch(program, watched)
    }

    ui.notify(`${watched ? 'Watching' : 'Stopped watching'} ${props.programs.length} program${props.programs.length === 1 ? '' : 's'}`)
    emit('done')
  } catch (failure) {
    ui.fail(failure)
  }
}

/**
 * Import each picked program without a vault, one after another.
 */
async function importAll(): Promise<void> {
  running.value = true
  progress.value = 0
  skipped.value = []

  let created = 0

  for (const program of importable.value) {
    try {
      if (!program.scope_fetched_at) await bountyApi.refresh(program.id)

      bounty.upsertProgram(await bountyApi.createVault(program.id, { confirm: true }))
      created += 1
    } catch (failure) {
      skipped.value.push({ name: program.name, reason: failure instanceof Error ? failure.message : 'failed' })
    }

    progress.value += 1
  }

  running.value = false
  confirming.value = false
  agreed.value = false
  bounty.invalidate()
  await vaults.load().catch(() => undefined)
  ui.notify(`${created} vault${created === 1 ? '' : 's'} created${skipped.value.length ? `, ${skipped.value.length} skipped` : ''}`)
  emit('done')
}
</script>

<template>
  <div class="p-pbulk" role="region" aria-label="Selected programs">
    <div class="p-pbulk__bar">
      <strong>{{ programs.length }} selected</strong>
      <PButton variant="ghost" size="sm" :disabled="running" @click="watchAll(true)">Watch</PButton>
      <PButton variant="ghost" size="sm" :disabled="running" @click="watchAll(false)">Unwatch</PButton>
      <PButton variant="accent" size="sm" :disabled="running || !importable.length" @click="confirming = !confirming">Import as vaults…</PButton>
      <span class="p-pbulk__spacer" />
      <PButton variant="ghost" size="sm" :disabled="running" @click="emit('clear')">Clear</PButton>
    </div>

    <div v-if="confirming" class="p-pbulk__confirm">
      <p>
        Creates {{ importable.length }} vault{{ importable.length === 1 ? '' : 's' }}, each scoped from its program's latest scope<template v-if="programs.length > importable.length"> ({{ programs.length - importable.length }} already have one)</template>.
        A listing is not permission to test: the program's rules are.
      </p>
      <label>
        <input v-model="agreed" type="checkbox" :disabled="running" />
        I have read the rules of these programs and may test their scope
      </label>
      <div class="p-pbulk__actions">
        <span v-if="running" class="p-pbulk__progress">{{ progress }} of {{ importable.length }}…</span>
        <PButton variant="ghost" size="sm" :disabled="running" @click="confirming = false">Cancel</PButton>
        <PButton variant="accent" size="sm" :disabled="!agreed || running" @click="importAll">Create vaults</PButton>
      </div>
    </div>

    <ul v-if="skipped.length" class="p-pbulk__skipped">
      <li v-for="item in skipped" :key="item.name"><strong>{{ item.name }}</strong> skipped: {{ item.reason }}</li>
    </ul>
  </div>
</template>

<style scoped>
.p-pbulk {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--r-3);
  background: color-mix(in srgb, var(--accent) 6%, var(--surface));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 22%, transparent);
}

.p-pbulk__bar {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
}

.p-pbulk__bar strong {
  margin-right: 6px;
  font-weight: 600;
}

.p-pbulk__spacer {
  flex: 1;
}

.p-pbulk__confirm {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--line);
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-pbulk__confirm p {
  margin: 0;
  line-height: 1.5;
}

.p-pbulk__confirm label {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--fg);
}

.p-pbulk__confirm input {
  accent-color: var(--accent);
}

.p-pbulk__actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
}

.p-pbulk__progress {
  margin-right: auto;
  font: 12px var(--font-mono);
}

.p-pbulk__skipped {
  margin: 0;
  padding: 0 0 0 16px;
  font-size: 12px;
  color: var(--fg-muted);
}
</style>

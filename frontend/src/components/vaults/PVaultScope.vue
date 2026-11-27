<script setup lang="ts">
/**
 * The vault's scope, editable in place. Every change is saved on the
 * backend at once; out-of-scope patterns always win over in-scope ones.
 * The backend validates again and stores patterns in canonical form.
 */

import { ref } from 'vue'
import PScopeList from './PScopeList.vue'
import type { Vault } from '@/types'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

interface Props {
  vault: Vault
}

const props = defineProps<Props>()

const ui = useUiStore()
const vaults = useVaultsStore()

const saving = ref<boolean>(false)

async function save(side: 'in' | 'out', next: string[], message: string): Promise<void> {
  const rules = { ...props.vault.scope_rules, [side]: next }

  saving.value = true

  try {
    await vaults.update(props.vault.id, { scope_rules: rules })
    ui.notify(message)
  } catch (error) {
    ui.fail(error)
  } finally {
    saving.value = false
  }
}

function add(side: 'in' | 'out', pattern: string): void {
  void save(side, [...props.vault.scope_rules[side], pattern], side === 'in' ? `${pattern} is in scope` : `${pattern} is excluded`)
}

function remove(side: 'in' | 'out', pattern: string): void {
  void save(side, props.vault.scope_rules[side].filter((item) => item !== pattern), `${pattern} removed from scope`)
}
</script>

<template>
  <section class="p-vault-scope">
    <header>
      <h2>Scope</h2>
      <p>Hosts, <code>*.domain</code>, IPs or CIDR ranges. Exclusions win.</p>
    </header>

    <div class="p-vault-scope__lists">
      <PScopeList
        title="In scope"
        tone="in"
        :patterns="vault.scope_rules.in"
        placeholder="*.example.com"
        :busy="saving"
        @add="(pattern) => add('in', pattern)"
        @remove="(pattern) => remove('in', pattern)"
      />

      <PScopeList
        title="Out of scope"
        tone="out"
        :patterns="vault.scope_rules.out"
        placeholder="admin.example.com"
        :busy="saving"
        @add="(pattern) => add('out', pattern)"
        @remove="(pattern) => remove('out', pattern)"
      />
    </div>
  </section>
</template>

<style scoped>
.p-vault-scope header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.p-vault-scope h2 {
  margin: 0;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-vault-scope header p {
  margin: 0;
  font-size: 12px;
  color: var(--fg-faint);
}

.p-vault-scope code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-subtle);
}

.p-vault-scope__lists {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
</style>

<script setup lang="ts">
/**
 * One token in the list: name, prefix, status, vaults, grant summary and
 * times, with edit, rotate and revoke. Revoking asks for a second click
 * in place; a revoked token can no longer change.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import type { Preset, TokenRead } from '@/api/connectionsTypes'
import { useVaultsStore } from '@/stores/vaults'
import { describeExpiry, relative } from '@/utils/connections/expiry'
import { summarize } from '@/utils/connections/grants'
import PConnStateChip from './PConnStateChip.vue'
import './connections.css'

interface Props {
  token:   TokenRead
  presets: Preset[]
  busy:    boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ edit: []; rotate: []; revoke: [] }>()

const vaults = useVaultsStore()

const confirming = ref<boolean>(false)

const live = computed<boolean>(() => props.token.status !== 'revoked')

const scope = computed<string>(() => {
  if (props.token.all_vaults) {
    return 'All vaults'
  }

  return props.token.vault_ids.map((id) => vaults.items.find((vault) => vault.id === id)?.name ?? `Vault ${id}`).join(', ')
})

/**
 * First click asks, second click revokes.
 */
function revoke(): void {
  if (!confirming.value) {
    confirming.value = true
    return
  }

  confirming.value = false
  emit('revoke')
}
</script>

<template>
  <article class="p-token-row" :class="{ 'is-dead': !live }">
    <div class="p-token-row__main">
      <div class="p-token-row__title">
        <strong>{{ token.name }}</strong>
        <PConnStateChip :status="token.status" />
        <span class="p-conn-mono p-token-row__prefix">{{ token.prefix }}</span>
      </div>

      <p v-if="token.description" class="p-token-row__description">{{ token.description }}</p>

      <div class="p-conn-meta">
        <span><b>{{ summarize(token.grants, presets) }}</b></span>
        <span>{{ scope }}</span>
        <span>Created {{ relative(token.created_at) }}</span>
        <span>{{ token.status === 'revoked' ? `Revoked ${relative(token.revoked_at)}${token.revoked_reason === 'rotated' ? ' (rotated)' : ''}` : describeExpiry(token.expires_at) }}</span>
        <span>{{ token.last_used_at ? `Last used ${relative(token.last_used_at)}${token.last_used_ip ? ` from ${token.last_used_ip}` : ''}` : 'Never used' }}</span>
        <span v-if="token.agent_count">{{ token.agent_count }} {{ token.agent_count === 1 ? 'agent' : 'agents' }}</span>
      </div>
    </div>

    <div v-if="live" class="p-conn-actions">
      <template v-if="confirming">
        <span class="p-token-row__ask" role="alert">Revoke now? Its next request is refused.</span>
        <PButton variant="ghost" size="sm" @click="confirming = false">Keep</PButton>
        <PButton variant="secondary" size="sm" class="p-conn-danger" :disabled="busy" @click="revoke">Revoke</PButton>
      </template>

      <template v-else>
        <PButton variant="ghost" size="sm" :disabled="busy" @click="emit('edit')">Edit</PButton>
        <PButton variant="ghost" size="sm" :disabled="busy" @click="emit('rotate')">Rotate</PButton>
        <PButton variant="ghost" size="sm" class="p-conn-danger" :disabled="busy" @click="revoke">Revoke</PButton>
      </template>
    </div>
  </article>
</template>

<style scoped>
.p-token-row {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 14px 16px;
}

.p-token-row.is-dead {
  opacity: 0.62;
}

.p-token-row__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.p-token-row__title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.p-token-row__title strong {
  font-size: 13.5px;
  font-weight: 600;
}

.p-token-row__prefix {
  color: var(--fg-faint);
}

.p-token-row__description {
  margin: 0;
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-token-row__ask {
  font-size: 12px;
  color: var(--fg-muted);
}
</style>

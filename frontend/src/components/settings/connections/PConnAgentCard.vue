<script setup lang="ts">
/**
 * One agent: what it declared about itself next to what its token
 * grants, its status from real activity, rename in place and disconnect.
 * Disconnect closes open streams; it does not revoke the token.
 */

import { computed, nextTick, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import type { AgentRead, Preset } from '@/api/connectionsTypes'
import { relative } from '@/utils/connections/expiry'
import { summarize } from '@/utils/connections/grants'
import PConnStateChip from './PConnStateChip.vue'
import './connections.css'

interface Props {
  agent:   AgentRead
  presets: Preset[]
}

const props = defineProps<Props>()

const emit = defineEmits<{ rename: [name: string]; disconnect: [] }>()

const editing = ref<boolean>(false)
const name = ref<string>('')
const field = ref<HTMLInputElement | null>(null)

const declared = computed<string[]>(() => Object.keys(props.agent.declared_capabilities))
const online = computed<boolean>(() => ['connected', 'connecting', 'degraded'].includes(props.agent.status))
const initial = computed<string>(() => props.agent.display_name.trim().charAt(0).toUpperCase() || '?')

/**
 * Start renaming.
 */
async function startRename(): Promise<void> {
  name.value = props.agent.display_name
  editing.value = true

  await nextTick()
  field.value?.select()
}

/**
 * Save the new name, if it changed.
 */
function commit(): void {
  const next = name.value.trim()

  editing.value = false

  if (next && next !== props.agent.display_name) {
    emit('rename', next)
  }
}
</script>

<template>
  <article class="p-agent">
    <span class="p-agent__avatar" aria-hidden="true">{{ initial }}</span>

    <div class="p-agent__main">
      <div class="p-agent__title">
        <input
          v-if="editing"
          ref="field"
          v-model="name"
          class="p-agent__name-input"
          aria-label="Agent name"
          maxlength="120"
          @keydown.enter.prevent="commit"
          @keydown.esc.prevent="editing = false"
          @blur="commit"
        />
        <strong v-else>{{ agent.display_name }}</strong>
        <PConnStateChip :status="agent.status" />
      </div>

      <div class="p-conn-meta">
        <span>{{ agent.implementation ?? 'Unnamed client' }}{{ agent.implementation_version ? ` ${agent.implementation_version}` : '' }}</span>
        <span>{{ agent.connection_type.toUpperCase() }}{{ agent.protocol_version ? ` · protocol ${agent.protocol_version}` : '' }}</span>
        <span>Last activity <b>{{ relative(agent.last_seen_at) }}</b>{{ agent.last_ip ? ` from ${agent.last_ip}` : '' }}</span>
        <span>Token <b>{{ agent.token_name }}</b> <span class="p-conn-mono">{{ agent.token_prefix }}</span></span>
        <span v-if="agent.open_streams">{{ agent.open_streams }} open {{ agent.open_streams === 1 ? 'stream' : 'streams' }}</span>
      </div>

      <dl class="p-agent__caps">
        <div>
          <dt>Declared by the client</dt>
          <dd>{{ declared.length ? declared.join(', ') : 'Nothing declared' }}</dd>
        </div>
        <div>
          <dt>Granted by Phantom</dt>
          <dd>{{ summarize(agent.granted, presets) }} · {{ agent.all_vaults ? 'all vaults' : `${agent.vault_ids.length} ${agent.vault_ids.length === 1 ? 'vault' : 'vaults'}` }}</dd>
        </div>
      </dl>
    </div>

    <div class="p-conn-actions">
      <PButton variant="ghost" size="sm" @click="startRename">Rename</PButton>
      <PButton variant="ghost" size="sm" :disabled="!online" title="Closes open streams; the next request reconnects. Revoke the token to keep it out." @click="emit('disconnect')">Disconnect</PButton>
    </div>
  </article>
</template>

<style scoped>
.p-agent {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 14px 16px;
}

.p-agent__avatar {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-2);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-weight: 600;
  font-size: 13px;
  color: var(--fg-muted);
}

.p-agent__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.p-agent__title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.p-agent__title strong {
  font-size: 13.5px;
  font-weight: 600;
}

.p-agent__name-input {
  height: 26px;
  padding: 0 8px;
  border-radius: var(--r-1);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--focus);
  color: var(--fg);
  font: inherit;
  font-size: 13px;
}

.p-agent__caps {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin: 2px 0 0;
}

.p-agent__caps dt {
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-agent__caps dd {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--fg-muted);
}
</style>

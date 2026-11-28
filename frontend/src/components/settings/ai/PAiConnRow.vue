<script setup lang="ts">
/**
 * One connection: a model provider (Standard AI) or a Bridge token with
 * the agent that connected with it. Name, type badge, status from real
 * activity or the last test, model or client, permission preset and
 * last activity; a menu to edit, test, enable, rotate, disconnect,
 * revoke or delete. Deleting and revoking ask again in the row.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useAiComposer } from '@/composables/useAiComposer'
import { useConnectionActions } from '@/composables/useConnectionActions'
import { relative } from '@/utils/connections/expiry'
import { type ConnectionRow, KIND_LABELS } from '@/utils/connections/unified'
import './ai.css'

interface Props {
  row: ConnectionRow
}

const props = defineProps<Props>()

const composer = useAiComposer()
const actions = useConnectionActions()

const confirming = ref<boolean>(false)

const dead = computed<boolean>(() => props.row.token !== null && props.row.token.status !== 'active')
const online = computed<boolean>(() => props.row.agents.some((agent) => ['connected', 'connecting', 'degraded'].includes(agent.status)))
const busy = computed<boolean>(() => actions.busy.value === props.row.key)

/**
 * Open the composer on this connection.
 */
function edit(): void {
  if (props.row.provider) {
    composer.editProvider(props.row.provider)
  } else if (props.row.token) {
    composer.editToken(props.row.token)
  }
}

/**
 * Delete the provider or revoke the token, once confirmed.
 */
function finish(): void {
  confirming.value = false
  void (props.row.provider ? actions.remove(props.row) : actions.revoke(props.row))
}
</script>

<template>
  <article class="p-ai-row" :class="{ 'is-dead': dead, 'is-off': row.status.tone === 'off' }" :data-kind="row.kind">
    <span class="p-ai-row__icon" aria-hidden="true"><PIcon :name="row.kind === 'standard' ? 'cpu' : 'plug'" :size="16" /></span>

    <button type="button" class="p-ai-row__main" :disabled="dead" :aria-label="`Edit ${row.name}`" @click="edit">
      <span class="p-ai-row__title">
        <strong>{{ row.name }}</strong>
        <span class="p-ai-kind-badge" :data-kind="row.kind">{{ KIND_LABELS[row.kind] }}</span>
        <span class="p-ai-status" :class="`is-${row.status.tone}`"><i aria-hidden="true" />{{ row.status.text }}</span>
      </span>

      <span class="p-ai-row__meta">
        <span class="p-conn-mono">{{ row.client }}</span>
        <span class="p-conn-mono">{{ row.detail }}</span>
        <span><b>{{ row.access }}</b></span>
        <span>{{ row.lastActivity ? `Active ${relative(row.lastActivity)}` : 'No activity yet' }}</span>
      </span>
    </button>

    <div v-if="confirming" class="p-ai-row__confirm" role="alert">
      <span>{{ row.provider ? 'Delete it? Its key goes, conversations stay.' : 'Revoke it? Its next request is refused.' }}</span>
      <PButton variant="ghost" size="sm" @click="confirming = false">Keep</PButton>
      <PButton variant="secondary" size="sm" class="p-conn-danger" :disabled="busy" @click="finish">{{ row.provider ? 'Delete' : 'Revoke' }}</PButton>
    </div>

    <DropdownMenu v-else-if="!dead">
      <DropdownMenuTrigger as-child>
        <button type="button" class="p-ai-row__more" :aria-label="`Actions for ${row.name}`" :disabled="busy">
          <PIcon name="more" :size="16" />
        </button>
      </DropdownMenuTrigger>

      <DropdownMenuContent align="end" class="w-52">
        <DropdownMenuItem @select="edit">{{ row.provider ? 'Edit' : 'Edit permissions' }}</DropdownMenuItem>

        <template v-if="row.provider">
          <DropdownMenuItem @select="actions.test(row)">Test connection</DropdownMenuItem>
          <DropdownMenuItem @select="actions.enable(row, !row.provider.enabled)">{{ row.provider.enabled ? 'Disable' : 'Enable' }}</DropdownMenuItem>
        </template>

        <template v-else>
          <DropdownMenuItem @select="actions.rotate(row)">Rotate token and show setup</DropdownMenuItem>
          <DropdownMenuItem v-if="online" @select="actions.disconnect(row)">Disconnect now</DropdownMenuItem>
        </template>

        <DropdownMenuSeparator />
        <DropdownMenuItem class="p-conn-danger" @select="confirming = true">{{ row.provider ? 'Delete…' : 'Revoke…' }}</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  </article>
</template>

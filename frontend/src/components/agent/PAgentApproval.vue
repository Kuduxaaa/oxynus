<script setup lang="ts">
/**
 * An approval request, compact: the operation in plain words with its
 * tool name, what it would change (the call's arguments, masked), what
 * it touches, the grant it relies on and the vault scope it would act
 * in, with Approve as the primary
 * action and Deny beside it while it waits (only the user decides).
 * Decided and expired requests stay as a quiet one-line record.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import type { Approval } from '@/api/bridgeTypes'
import { t } from '@/i18n'
import { approvalCard, approvalChange, scopeSummary } from '@/utils/agent/approvals'
import { useVaultsStore } from '@/stores/vaults'
import { pretty, toolLabel } from '@/utils/agent/tools'
import { maskText } from '@/utils/secrets'
import PAgentRefChip from './PAgentRefChip.vue'
import './agent-work.css'

interface Props {
  approval: Approval | undefined
  fallback: string
}

const props = defineProps<Props>()

const emit = defineEmits<{ decide: [decision: 'approve' | 'deny'] }>()

const busy = ref<boolean>(false)
const vaults = useVaultsStore()

const scope = computed<string | null>(() => scopeSummary(vaults.items.find((vault) => vault.id === props.approval?.vault_id)))

const card = computed(() => (props.approval ? approvalCard(props.approval) : null))
const change = computed(() => approvalChange(card.value?.reason ?? null))
const title = computed<string>(() => (card.value ? toolLabel(card.value.operation) : ''))

function decide(decision: 'approve' | 'deny'): void {
  busy.value = true
  emit('decide', decision)
  window.setTimeout(() => (busy.value = false), 1200)
}
</script>

<template>
  <section v-if="card" class="p-turn p-approval" :class="{ 'is-pending': card.actionable }" role="group" :aria-label="t('agent.approval.aria', { title })">
    <div class="p-approval__head">
      <span class="p-approval__eyebrow">{{ card.actionable ? t('agent.approval.needed') : card.stateLabel }}</span>
      <span v-if="card.expires" class="p-approval__expires">{{ card.expires }}</span>
    </div>

    <p class="p-approval__operation">
      <span>{{ maskText(title) }}</span>
      <code>{{ maskText(card.operation) }}</code>
    </p>

    <template v-if="card.actionable">
      <pre v-if="change.args" class="p-approval__change" :aria-label="t('agent.approval.changes')">{{ maskText(pretty(change.args)) }}</pre>
      <p v-else-if="change.text" class="p-approval__reason">{{ maskText(change.text) }}</p>

      <dl class="p-approval__facts">
        <template v-if="card.resources.length">
          <dt>{{ t('agent.approval.touches') }}</dt>
          <dd><PAgentRefChip v-for="item in card.resources" :key="`${item.kind}:${item.id}`" :item="item" /></dd>
        </template>
        <template v-if="card.grant">
          <dt>{{ t('agent.approval.grant') }}</dt>
          <dd>{{ card.grant }}</dd>
        </template>
        <template v-if="scope">
          <dt>{{ t('agent.approval.scope') }}</dt>
          <dd>{{ scope }}</dd>
        </template>
        <template v-if="card.note">
          <dt>{{ t('agent.approval.note') }}</dt>
          <dd>{{ maskText(card.note) }}</dd>
        </template>
      </dl>

      <div class="p-approval__actions">
        <PButton variant="accent" size="sm" :disabled="busy" @click="decide('approve')">{{ t('agent.approval.approve') }}</PButton>
        <PButton variant="ghost" size="sm" :disabled="busy" @click="decide('deny')">{{ t('agent.approval.deny') }}</PButton>
      </div>
    </template>
  </section>

  <section v-else class="p-turn p-approval" role="group" :aria-label="t('agent.approval.request')">
    <div class="p-approval__head"><span class="p-approval__eyebrow">{{ t('agent.approval.request') }}</span></div>
    <p class="p-approval__reason">{{ maskText(fallback) }}</p>
  </section>
</template>

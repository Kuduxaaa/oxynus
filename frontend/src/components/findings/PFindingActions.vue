<script setup lang="ts">
/**
 * Footer actions of the finding inspector: validate, re-test, report,
 * attach to the agent conversation, and delete confirmed in place.
 */

import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useAttachToAgent } from '@/composables/useAttachToAgent'
import { triageDraft } from '@/utils/agent/researchTasks'
import type { FindingInspectorState } from '@/composables/useFindingInspector'
import type { Finding } from '@/types'

interface Props {
  finding: Finding
  state:   FindingInspectorState
}

defineProps<Props>()

const agent = useAttachToAgent()
</script>

<template>
  <footer class="p-finding-actions">
    <Transition name="p-finding-actions-swap" mode="out-in">
      <div v-if="state.confirmingDelete.value" key="confirm" class="p-finding-actions__row">
        <span class="p-finding-actions__confirm">Delete this finding and its evidence?</span>
        <PButton variant="ghost" :disabled="state.busy.value" @click="state.confirmingDelete.value = false">Keep</PButton>
        <button type="button" class="p-finding-actions__danger" :disabled="state.busy.value" @click="state.remove">Delete</button>
      </div>

      <div v-else key="actions" class="p-finding-actions__row">
        <PButton
          variant="ghost"
          :disabled="state.busy.value || finding.status === 'VALIDATED'"
          @click="state.patch({ status: 'VALIDATED' }, 'Finding validated')"
        >
          <template #icon><PIcon name="check" :size="12" /></template>
          Validate
        </PButton>

        <PButton variant="ghost" @click="state.retest">
          <template #icon><PIcon name="refresh" :size="12" /></template>
          Re-test
        </PButton>

        <PButton variant="ghost" title="Put a triage request for this finding, with its validation and severity methods, into the agent composer to review and send" @click="agent.start(triageDraft(finding))">
          <template #icon><PIcon name="agent" :size="12" /></template>
          Triage with agent
        </PButton>

        <PButton variant="ghost" @click="state.confirmingDelete.value = true">Delete</PButton>

        <span class="p-finding-actions__spacer" />

        <PButton
          variant="primary"
          :disabled="state.busy.value || finding.status === 'REPORTED'"
          @click="state.patch({ status: 'REPORTED' }, 'Finding marked as reported')"
        >
          <template #icon><PIcon name="external" :size="12" /></template>
          Mark reported
        </PButton>
      </div>
    </Transition>
  </footer>
</template>

<style scoped>
.p-finding-actions {
  flex-shrink: 0;
  padding: 12px 16px;
  box-shadow: inset 0 1px 0 var(--line);
}

.p-finding-actions__row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.p-finding-actions__spacer {
  flex: 1;
}

.p-finding-actions__confirm {
  flex: 1;
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-finding-actions__danger {
  height: 30px;
  padding: 0 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--on-solid);
  background: var(--danger-solid);
  transition: background-color var(--dur-fast) var(--ease);
}

.p-finding-actions__danger:hover:not(:disabled) {
  background: var(--danger-solid-hover);
}

.p-finding-actions-swap-enter-active,
.p-finding-actions-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease-out);
}

.p-finding-actions-swap-enter-from,
.p-finding-actions-swap-leave-to {
  opacity: 0;
  transform: translateY(4px);
}
</style>

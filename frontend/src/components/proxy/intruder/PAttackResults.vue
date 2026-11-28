<script setup lang="ts">
/**
 * Results of an attack: filters and export on top, the virtualized
 * table, and the selected result below it (request and response side by
 * side, height set by a divider) or beside it, as the toolbar switch or
 * Alt+L chooses; the agent panel in a narrow window shows it below.
 * Live while the attack runs.
 */

import { onBeforeUnmount, onMounted, ref, toRef } from 'vue'
import PSplitDivider from '@/components/atoms/PSplitDivider.vue'
import PDetailLayoutSwitch from '@/components/proxy/PDetailLayoutSwitch.vue'
import PResultDetail from './PResultDetail.vue'
import PResultTable from './PResultTable.vue'
import PResultsToolbar from './PResultsToolbar.vue'
import type { Attack } from '@/api/intruderTypes'
import type { FlowDetail } from '@/api/types'
import { useAttackResults } from '@/composables/useAttackResults'
import { useDetailGrid } from '@/composables/useDetailLayout'
import { useResultActions } from '@/composables/useResultActions'
import { isLayoutShortcut, TABLE_SPLIT } from '@/utils/detailLayout'

interface Props {
  attack: Attack
}

const props = defineProps<Props>()

const emit = defineEmits<{
  repeat:   [flow: FlowDetail]
  compared: []
}>()

const attackRef = toRef(props, 'attack')
const state = useAttackResults(attackRef)
const actions = useResultActions(attackRef, {
  repeat:   (flow) => emit('repeat', flow),
  compared: () => emit('compared'),
})

const pane = ref<HTMLElement | null>(null)

const { state: layout, effective, below, rows } = useDetailGrid('intruder', pane, () => true)

function onKeydown(event: KeyboardEvent): void {
  if (isLayoutShortcut(event)) {
    event.preventDefault()
    layout.toggle()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div ref="pane" class="p-attack-results">
    <PResultsToolbar :state="state" :actions="actions">
      <template #layout>
        <PDetailLayoutSwitch v-model="layout.chosen.value" :effective="effective" />
      </template>
    </PResultsToolbar>

    <div class="p-attack-results__body" :class="{ 'is-bottom': below }" :style="rows">
      <PResultTable :state="state" :actions="actions" />

      <PSplitDivider
        v-if="below"
        v-model="layout.tableRatio.value"
        orientation="horizontal"
        :min="TABLE_SPLIT.min"
        :max="TABLE_SPLIT.max"
        :reset="TABLE_SPLIT.reset"
        :step="0.05"
        label="Resize results table and result detail"
      />

      <PResultDetail :attack="attack" :detail="state.detail.value" :index="state.selected.value" :below="below" />
    </div>
  </div>
</template>

<style scoped>
.p-attack-results {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-attack-results__body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
}

.p-attack-results__body.is-bottom {
  grid-template-columns: minmax(0, 1fr);
}
</style>

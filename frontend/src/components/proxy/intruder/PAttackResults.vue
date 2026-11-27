<script setup lang="ts">
/**
 * Results of an attack: filters and export on top, the virtualized
 * table, and the selected result beside it. Live while the attack runs.
 */

import { toRef } from 'vue'
import PResultDetail from './PResultDetail.vue'
import PResultTable from './PResultTable.vue'
import PResultsToolbar from './PResultsToolbar.vue'
import type { Attack } from '@/api/intruderTypes'
import type { FlowDetail } from '@/api/types'
import { useAttackResults } from '@/composables/useAttackResults'
import { useResultActions } from '@/composables/useResultActions'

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
</script>

<template>
  <div class="p-attack-results">
    <PResultsToolbar :state="state" :actions="actions" />

    <div class="p-attack-results__body">
      <PResultTable :state="state" :actions="actions" />
      <PResultDetail :attack="attack" :detail="state.detail.value" :index="state.selected.value" />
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
</style>

<script setup lang="ts">
/**
 * Targets view: secondary nav with search and status filter, target detail,
 * and the finding inspector.
 */
import { computed, ref } from 'vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PTargetDetail from '@/components/organisms/PTargetDetail.vue'
import PFindingInspector from '@/components/organisms/PFindingInspector.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PTargetTypeGlyph from '@/components/molecules/PTargetTypeGlyph.vue'
import PSearchInput from '@/components/atoms/PSearchInput.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PButton from '@/components/atoms/PButton.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PFilterChip from '@/components/atoms/PFilterChip.vue'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { fmtRel } from '@/utils/time'

type FilterKey = 'all' | 'active' | 'vulnerable' | 'archived'

const targets = useTargetsStore()
const vaults = useVaultsStore()
const ui = useUiStore()

const search = ref<string>('')
const filter = ref<FilterKey>('all')

const FILTERS: FilterKey[] = ['all', 'active', 'vulnerable', 'archived']

const filtered = computed(() => {
  const query = search.value.trim().toLowerCase()

  return targets.items.filter((t) => {
    const matchesFilter = filter.value === 'all' || t.status.toLowerCase() === filter.value
    const matchesSearch = !query || t.identifier.toLowerCase().includes(query)

    return matchesFilter && matchesSearch
  })
})
</script>

<template>
  <PSecondaryNav
    title="Targets"
    :footer="`${filtered.length} of ${targets.items.length} targets`"
  >
    <template #action>
      <PIconButton tooltip="Add target" shortcut="N" @click="ui.open(vaults.active ? 'target' : 'vault')">
        <PIcon name="plus" :size="14" />
      </PIconButton>
    </template>

    <div class="p-targets__filters">
      <PSearchInput v-model="search" placeholder="Filter targets…" />
      <div class="p-targets__chips">
        <PFilterChip
          v-for="f in FILTERS"
          :key="f"
          :active="filter === f"
          @click="filter = f"
        >{{ f }}</PFilterChip>
      </div>
    </div>

    <PNavRow
      v-for="t in filtered"
      :key="t.id"
      :active="t.id === targets.activeId"
      :label="t.identifier"
      :sub="t.last_scanned_at ? `scanned ${fmtRel(t.last_scanned_at)}` : 'never scanned'"
      @click="targets.setActive(t.id)"
    >
      <template #leading>
        <PTargetTypeGlyph :type="t.target_type" />
      </template>
      <template v-if="t.findings_count > 0" #trailing>
        <span class="tabular">{{ t.findings_count }}</span>
      </template>
    </PNavRow>
  </PSecondaryNav>

  <PMainPanel>
    <PTargetDetail v-if="targets.active" :target="targets.active" />
    <PEmptyTorii
      v-else-if="!vaults.active"
      title="No vault open"
      hint="Targets live inside a vault. Create or pick one first."
    />
    <PEmptyTorii
      v-else-if="!targets.loading && !targets.items.length"
      title="No targets yet"
      :hint="`Add a host, URL, or wildcard inside the scope of ${vaults.active.name}.`"
    >
      <template #action>
        <PButton variant="accent" @click="ui.open('target')">
          <template #icon><PIcon name="plus" :size="12" /></template>
          Add target
        </PButton>
      </template>
    </PEmptyTorii>
    <PEmptyTorii
      v-else-if="!targets.loading"
      title="Select a target"
      hint="Pick one from the list to see its scans and findings."
    />
  </PMainPanel>

  <PFindingInspector />
</template>

<style scoped>
.p-targets__filters {
  padding: 0 4px 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.p-targets__chips {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}
</style>

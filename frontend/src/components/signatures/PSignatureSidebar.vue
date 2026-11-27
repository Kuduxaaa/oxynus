<script setup lang="ts">
/**
 * Signature catalogue: search by name, id or tag, a filter (all, active,
 * custom) with counts, and the matching signatures grouped by category
 * with their severity and an "off" mark when disabled.
 */

import PFilterChip from '@/components/atoms/PFilterChip.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
import PSearchInput from '@/components/atoms/PSearchInput.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { useSignatureList, type SignatureFilter } from '@/composables/useSignatureList'
import { useTemplatesStore } from '@/stores/templates'
import { useUiStore } from '@/stores/ui'

const emit = defineEmits<{ select: [id: string] }>()

const FILTERS: { value: SignatureFilter; label: string }[] = [
  { value: 'all',    label: 'All' },
  { value: 'active', label: 'Active' },
  { value: 'custom', label: 'Custom' },
]

const templates = useTemplatesStore()
const ui = useUiStore()

const { query, filter, counts, groups, shown } = useSignatureList()
</script>

<template>
  <PSecondaryNav title="Signatures" :footer="`${shown} of ${counts.all} · ${counts.active} active`">
    <template #action>
      <PIconButton tooltip="New signature" shortcut="N" @click="ui.open('signature')">
        <PIcon name="plus" :size="14" />
      </PIconButton>
    </template>

    <div class="p-sig-side__filters">
      <PSearchInput v-model="query" placeholder="Name, id or tag…" />
      <div class="p-sig-side__chips">
        <PFilterChip v-for="item in FILTERS" :key="item.value" :active="filter === item.value" @click="filter = item.value">
          {{ item.label }}
          <span class="p-sig-side__count">{{ counts[item.value] }}</span>
        </PFilterChip>
      </div>
    </div>

    <div v-if="templates.loading && !templates.items.length" class="p-sig-side__loading" role="status" aria-busy="true" aria-label="Loading">
      <span v-for="index in 6" :key="index" class="phantom-skeleton" aria-hidden="true" />
    </div>

    <p v-else-if="templates.loaded && !shown" class="p-sig-side__empty">
      {{ counts.all ? 'No signature matches.' : 'No signatures yet.' }}
    </p>

    <section v-for="group in groups" :key="group.category" class="p-sig-side__group">
      <h3>
        <span>{{ group.category }}</span>
        <span>{{ group.items.length }}</span>
      </h3>

      <PNavRow
        v-for="item in group.items"
        :key="item.id"
        :active="item.id === templates.activeId"
        :label="item.name"
        :sub="item.signature_id"
        :class="{ 'is-off': !item.is_active }"
        @click="emit('select', item.id)"
      >
        <template #leading>
          <span class="p-sig-side__sev" :style="{ background: `var(--sev-${item.severity})` }" :title="item.severity" />
        </template>
        <template v-if="!item.is_active" #trailing>
          <span class="p-sig-side__off">Off</span>
        </template>
      </PNavRow>
    </section>
  </PSecondaryNav>
</template>

<style scoped>
.p-sig-side__filters {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 0 0 10px;
}

.p-sig-side__chips {
  display: flex;
  gap: 4px;
}

.p-sig-side__count {
  margin-left: 4px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--fg-faint);
}

.p-sig-side__loading {
  display: grid;
  gap: 6px;
  padding: 4px 8px;
}

.p-sig-side__loading span {
  height: 30px;
  border-radius: var(--r-2);
}

.p-sig-side__empty {
  margin: 0;
  padding: 12px 8px;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-sig-side__group {
  margin-bottom: 10px;
}

.p-sig-side__group h3 {
  display: flex;
  justify-content: space-between;
  margin: 0;
  padding: 8px 8px 4px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-sig-side__group h3 span:last-child {
  font-family: var(--font-mono);
  letter-spacing: 0;
}

.p-sig-side__sev {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  display: inline-block;
}

.p-sig-side__group :deep(.is-off) {
  opacity: 0.55;
}

.p-sig-side__off {
  font-size: 10.5px;
  font-weight: 600;
  color: var(--fg-faint);
}
</style>

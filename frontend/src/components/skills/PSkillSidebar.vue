<script setup lang="ts">
/**
 * The skill library: search by name, id or summary, a filter by where a
 * skill lives (built-in, the user's own, the open vault's) with counts,
 * and the matching skills grouped by category. New and Import sit in the
 * header; an imported SKILL.md goes to the user's library.
 */

import { computed, ref } from 'vue'
import PFilterChip from '@/components/atoms/PFilterChip.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
import PSearchInput from '@/components/atoms/PSearchInput.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import type { SkillScope, SkillSummary } from '@/api/skillTypes'
import { t } from '@/i18n'
import { useSkillsStore } from '@/stores/skills'
import PSkillNavRow from './PSkillNavRow.vue'

type Filter = 'all' | SkillScope

const emit = defineEmits<{
  select: [id: string]
  create: []
  import: [file: File]
}>()

const skills = useSkillsStore()

const query = ref<string>('')
const filter = ref<Filter>('all')
const picker = ref<HTMLInputElement | null>(null)

const filters = computed<Filter[]>(() => (skills.library === null ? ['all', 'builtin', 'global'] : ['all', 'builtin', 'global', 'vault']))

const counts = computed<Record<Filter, number>>(() => {
  const found: Record<Filter, number> = { all: skills.items.length, builtin: 0, global: 0, vault: 0 }

  for (const item of skills.items) {
    found[item.scope]++
  }

  return found
})

const matching = computed<SkillSummary[]>(() => {
  const needle = query.value.trim().toLowerCase()

  return skills.items.filter((item) =>
    (filter.value === 'all' || item.scope === filter.value)
    && (!needle || `${item.name} ${item.id} ${item.summary}`.toLowerCase().includes(needle)))
})

const groups = computed(() => {
  const found = new Map<string, SkillSummary[]>()

  for (const item of matching.value) {
    found.set(item.category, [...(found.get(item.category) ?? []), item])
  }

  return [...found.entries()].map(([category, items]) => ({ category, label: skills.label(category), items }))
})

const footer = computed<string>(() => t('skills.side.footer', {
  shown: matching.value.length,
  total: skills.items.length,
  on:    skills.items.filter((item) => item.enabled).length,
}))

function picked(event: Event): void {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]

  if (file) {
    emit('import', file)
  }

  input.value = ''
}
</script>

<template>
  <PSecondaryNav :title="t('skills.title')" :footer="footer">
    <template #action>
      <PIconButton :tooltip="t('skills.side.import')" @click="picker?.click()">
        <PIcon name="upload" :size="14" />
      </PIconButton>
      <PIconButton :tooltip="t('skills.side.new')" shortcut="N" @click="emit('create')">
        <PIcon name="plus" :size="14" />
      </PIconButton>
      <input ref="picker" type="file" accept=".md,text/markdown,text/plain" hidden @change="picked" />
    </template>

    <div class="p-skill-side__filters">
      <PSearchInput v-model="query" :placeholder="t('skills.side.search')" />
      <div class="p-skill-side__chips">
        <PFilterChip v-for="item in filters" :key="item" :active="filter === item" @click="filter = item">
          {{ t(`skills.filter.${item}`) }}
          <span class="p-skill-side__count">{{ counts[item] }}</span>
        </PFilterChip>
      </div>
    </div>

    <div v-if="skills.loading && !skills.items.length" class="p-skill-side__loading" role="status" aria-busy="true">
      <span v-for="index in 5" :key="index" class="phantom-skeleton" aria-hidden="true" />
    </div>

    <p v-else-if="skills.loaded && !matching.length" class="p-skill-side__empty">
      {{ skills.items.length ? t('skills.side.noMatch') : t('skills.side.none') }}
    </p>

    <section v-for="group in groups" :key="group.category" class="p-skill-side__group">
      <h3>
        <span>{{ group.label }}</span>
        <span>{{ group.items.length }}</span>
      </h3>

      <PSkillNavRow
        v-for="item in group.items"
        :key="`${item.scope}:${item.id}`"
        :skill="item"
        :active="!skills.creating && item.id === skills.activeId"
        @select="(id: string) => emit('select', id)"
      />
    </section>
  </PSecondaryNav>
</template>

<style scoped>
.p-skill-side__filters {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 0 0 10px;
}

.p-skill-side__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.p-skill-side__count {
  margin-left: 4px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--fg-faint);
}

.p-skill-side__loading {
  display: grid;
  gap: 6px;
  padding: 4px 8px;
}

.p-skill-side__loading span {
  height: 30px;
  border-radius: var(--r-2);
}

.p-skill-side__empty {
  margin: 0;
  padding: 12px 8px;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-skill-side__group {
  margin-bottom: 10px;
}

.p-skill-side__group h3 {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin: 0;
  padding: 8px 8px 4px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-skill-side__group h3 span:last-child {
  font-family: var(--font-mono);
  letter-spacing: 0;
}
</style>

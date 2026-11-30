<script setup lang="ts">
/**
 * The filter bar above the program table: search, then one chip per
 * filter (submissions, rewards, visibility, asset type, scope changes,
 * badges), and the saved views (`views` slot). A chip shows its
 * value when set and opens a small menu to change it; **Clear** resets
 * them. Results and paging stay on the right.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuLabel, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { ProgramFlag } from '@/api/bountyTypes'
import { FLAGS } from '@/utils/bounty'
import { CHOICES, activeCount, choiceLabel, type ProgramFilters } from '@/utils/programFilters'

const props = defineProps<{ modelValue: ProgramFilters; summary: string; refreshing?: boolean }>()

const emit = defineEmits<{ 'update:modelValue': [value: ProgramFilters] }>()

const CHIPS = [
  { kind: 'submissions', label: 'Submissions' },
  { kind: 'rewards', label: 'Rewards' },
  { kind: 'visibility', label: 'Visibility' },
  { kind: 'assetType', label: 'Asset type' },
  { kind: 'scope', label: 'Scope' },
] as const

function set<K extends keyof ProgramFilters>(key: K, value: ProgramFilters[K]): void {
  emit('update:modelValue', { ...props.modelValue, [key]: value })
}

function toggleFlag(flag: ProgramFlag, on: boolean): void {
  const flags = props.modelValue.flags.filter((item) => item !== flag)

  set('flags', on ? [...flags, flag] : flags)
}

function clear(): void {
  emit('update:modelValue', { ...props.modelValue, submissions: 'any', rewards: 'any', visibility: 'any', assetType: 'any', scope: 'any', flags: [] })
}
</script>

<template>
  <div class="p-pfilters">
    <label class="p-pfilters__search">
      <PIcon name="search" :size="13" />
      <input :value="modelValue.search" type="search" placeholder="Search programs" aria-label="Search programs" @input="set('search', ($event.target as HTMLInputElement).value)" />
    </label>

    <DropdownMenu v-for="chip in CHIPS" :key="chip.kind">
      <DropdownMenuTrigger as-child>
        <button type="button" class="p-pfilters__chip" :class="{ 'is-set': modelValue[chip.kind] !== 'any' }">
          <span>{{ chip.label }}</span>
          <strong v-if="modelValue[chip.kind] !== 'any'">{{ choiceLabel(chip.kind, modelValue[chip.kind]) }}</strong>
          <PIcon name="chevron-down" :size="11" />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" class="w-48">
        <DropdownMenuLabel>{{ chip.label }}</DropdownMenuLabel>
        <DropdownMenuRadioGroup :model-value="modelValue[chip.kind]" @update:model-value="(value) => set(chip.kind, value as never)">
          <DropdownMenuRadioItem v-for="[value, label] in CHOICES[chip.kind]" :key="value" :value="value">{{ label }}</DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>

    <DropdownMenu>
      <DropdownMenuTrigger as-child>
        <button type="button" class="p-pfilters__chip" :class="{ 'is-set': modelValue.flags.length }">
          <span>Badges</span>
          <strong v-if="modelValue.flags.length">{{ modelValue.flags.map((flag) => FLAGS.find((item) => item.id === flag)?.short).join(' ') }}</strong>
          <PIcon name="chevron-down" :size="11" />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" class="w-60">
        <DropdownMenuLabel>Programs with every checked badge</DropdownMenuLabel>
        <DropdownMenuCheckboxItem
          v-for="flag in FLAGS"
          :key="flag.id"
          :model-value="modelValue.flags.includes(flag.id)"
          @update:model-value="(on: boolean) => toggleFlag(flag.id, on)"
          @select.prevent
        >
          <span class="p-pfilters__flag">{{ flag.label }}<abbr>{{ flag.short }}</abbr></span>
        </DropdownMenuCheckboxItem>
      </DropdownMenuContent>
    </DropdownMenu>

    <button v-if="activeCount(modelValue)" type="button" class="p-pfilters__clear" @click="clear">Clear</button>

    <slot name="views" />

    <span class="p-pfilters__summary">
      <span v-if="refreshing" class="p-pfilters__dot" title="Updating" />
      {{ summary }}
    </span>
  </div>
</template>

<style scoped>
.p-pfilters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.p-pfilters__search {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 240px;
  height: 30px;
  margin-right: 4px;
  padding: 0 10px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  color: var(--fg-faint);
}

.p-pfilters__search:focus-within {
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 55%, transparent);
}

.p-pfilters__search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  font: inherit;
  font-size: 12.5px;
  color: var(--fg);
}

.p-pfilters__chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px;
  border: 1px dashed var(--line);
  border-radius: 999px;
  background: transparent;
  font: inherit;
  font-size: 12px;
  color: var(--fg-muted);
  cursor: pointer;
  transition: background-color 120ms ease, color 120ms ease;
}

.p-pfilters__chip:hover,
.p-pfilters__chip[data-state='open'] {
  background: var(--hover);
  color: var(--fg);
}

.p-pfilters__chip.is-set {
  border-style: solid;
  border-color: color-mix(in srgb, var(--accent) 35%, transparent);
  background: color-mix(in srgb, var(--accent) 8%, transparent);
  color: var(--fg);
}

.p-pfilters__chip strong {
  font-weight: 600;
}

.p-pfilters__chip :deep(svg) {
  color: var(--fg-faint);
}

.p-pfilters__clear {
  height: 30px;
  padding: 0 8px;
  border: 0;
  background: none;
  font: inherit;
  font-size: 12px;
  color: var(--fg-muted);
  cursor: pointer;
}

.p-pfilters__clear:hover {
  color: var(--fg);
}

.p-pfilters__summary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-left: auto;
  font: 12px var(--font-mono);
  color: var(--fg-faint);
}

.p-pfilters__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  animation: p-pfilters-pulse 1s ease-in-out infinite alternate;
}

@keyframes p-pfilters-pulse {
  from { opacity: 0.3; }
}

.p-pfilters__flag {
  display: flex;
  flex: 1;
  justify-content: space-between;
  gap: 12px;
}

.p-pfilters__flag abbr {
  font: 500 10px var(--font-mono);
  color: var(--fg-faint);
  text-decoration: none;
}
</style>

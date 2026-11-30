<script setup lang="ts">
/**
 * One page of the program directory as a table: the program and its
 * handle, submissions, rewards, when it started, your reports and
 * earnings, scope size, the platform's badges and the linked vault.
 * Sortable columns say so (`aria-sort`); a click sorts, a second click
 * reverses. Checkboxes pick programs for bulk actions; a row opens the
 * program, and right click (or Shift+F10) gives its menu.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { BountyProgram, ProgramSort } from '@/api/bountyTypes'
import { FLAGS, SUBMISSIONS, VISIBILITY, money, startedLabel } from '@/utils/bounty'
import { programMenu, type ProgramAction } from '@/utils/menus/program'
import { onMenuKey } from '@/utils/menuKey'

interface Props {
  programs: BountyProgram[]
  sort:     ProgramSort
  order:    'asc' | 'desc'
  selected: Set<number>
  busy?:    boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{
  sort:   [column: ProgramSort]
  open:   [program: BountyProgram]
  pick:   [program: BountyProgram, on: boolean]
  all:    [on: boolean]
  action: [action: ProgramAction, program: BountyProgram]
}>()

const allPicked = computed<boolean>(() => props.programs.length > 0 && props.programs.every((program) => props.selected.has(program.id)))
const somePicked = computed<boolean>(() => !allPicked.value && props.programs.some((program) => props.selected.has(program.id)))

function ariaSort(column: ProgramSort): 'ascending' | 'descending' | 'none' {
  return props.sort === column ? (props.order === 'asc' ? 'ascending' : 'descending') : 'none'
}

function reports(program: BountyProgram): string {
  if (program.my_reports === null) return '—'

  return program.my_valid_reports !== null && program.my_reports ? `${program.my_valid_reports} / ${program.my_reports}` : String(program.my_reports)
}

function rewards(program: BountyProgram): string {
  return program.offers_bounties === null ? '—' : program.offers_bounties ? 'Bounty' : 'VDP'
}
</script>

<template>
  <div class="p-ptable" :class="{ 'is-busy': busy }">
    <table>
      <colgroup>
        <col class="is-pick" />
        <col class="is-program" />
        <col class="is-state" />
        <col class="is-rewards" />
        <col class="is-num" />
        <col class="is-num" />
        <col class="is-num" />
        <col class="is-num" />
        <col class="is-badges" />
        <col class="is-link" />
      </colgroup>
      <thead>
        <tr>
          <th class="p-ptable__pick">
            <input type="checkbox" :checked="allPicked" :indeterminate="somePicked" aria-label="Select programs on this page" @change="emit('all', ($event.target as HTMLInputElement).checked)" />
          </th>
          <th :aria-sort="ariaSort('name')"><button type="button" @click="emit('sort', 'name')">Program<PIcon v-if="sort === 'name'" :name="order === 'asc' ? 'chevron-up' : 'chevron-down'" :size="11" /></button></th>
          <th>Submissions</th>
          <th>Rewards</th>
          <th :aria-sort="ariaSort('started')" class="is-num"><button type="button" @click="emit('sort', 'started')">Since<PIcon v-if="sort === 'started'" :name="order === 'asc' ? 'chevron-up' : 'chevron-down'" :size="11" /></button></th>
          <th :aria-sort="ariaSort('reports')" class="is-num"><button type="button" title="Valid of all your reports" @click="emit('sort', 'reports')">Reports<PIcon v-if="sort === 'reports'" :name="order === 'asc' ? 'chevron-up' : 'chevron-down'" :size="11" /></button></th>
          <th :aria-sort="ariaSort('earned')" class="is-num"><button type="button" @click="emit('sort', 'earned')">Earned<PIcon v-if="sort === 'earned'" :name="order === 'asc' ? 'chevron-up' : 'chevron-down'" :size="11" /></button></th>
          <th :aria-sort="ariaSort('scope')" class="is-num"><button type="button" title="Items in the latest scope snapshot" @click="emit('sort', 'scope')">Scope<PIcon v-if="sort === 'scope'" :name="order === 'asc' ? 'chevron-up' : 'chevron-down'" :size="11" /></button></th>
          <th>Badges</th>
          <th><span class="sr-only">Vault</span></th>
        </tr>
      </thead>
      <tbody>
        <ContextMenu v-for="program in programs" :key="program.id" :modal="false">
          <ContextMenuTrigger as-child>
            <tr
              class="p-ptable__row"
              :class="{ 'is-unlisted': !program.listed, 'is-picked': selected.has(program.id) }"
              tabindex="0"
              @click="emit('open', program)"
              @keydown.enter.self="emit('open', program)"
              @keydown="onMenuKey"
            >
              <td class="p-ptable__pick" @click.stop>
                <input type="checkbox" :checked="selected.has(program.id)" :aria-label="`Select ${program.name}`" @change="emit('pick', program, ($event.target as HTMLInputElement).checked)" />
              </td>
              <td class="p-ptable__program">
                <strong>
                  <PIcon v-if="program.watched" name="star" :size="11" class="p-ptable__star" />
                  {{ program.name }}
                </strong>
                <small>{{ program.handle }} · {{ VISIBILITY[program.visibility] }}<template v-if="!program.listed"> · no longer listed</template></small>
              </td>
              <td><span class="p-ptable__state" :class="`is-${program.submissions}`">{{ SUBMISSIONS[program.submissions] }}</span></td>
              <td :class="{ 'is-faint': !program.offers_bounties }">{{ rewards(program) }}</td>
              <td class="is-num is-faint">{{ startedLabel(program.started_at) }}</td>
              <td class="is-num" :class="{ 'is-faint': !program.my_reports }">{{ reports(program) }}</td>
              <td class="is-num" :class="{ 'is-faint': !program.my_earned }">{{ program.my_earned ? money(program.my_earned, program.currency) : '—' }}</td>
              <td class="is-num" :class="{ 'is-faint': !program.scope_items }">{{ program.scope_items || '—' }}</td>
              <td>
                <span class="p-ptable__badges">
                  <abbr v-for="flag in FLAGS.filter((item) => program[item.id])" :key="flag.id" :title="flag.hint">{{ flag.short }}</abbr>
                </span>
              </td>
              <td class="p-ptable__link">
                <span v-if="program.pending_review" class="p-ptable__review">Review scope</span>
                <PIcon v-else-if="program.vault_id" name="vault" :size="13" title="Has a vault" />
              </td>
            </tr>
          </ContextMenuTrigger>
          <PObjectMenu :items="programMenu(program)" :label="program.name" @pick="(action: ProgramAction) => emit('action', action, program)" />
        </ContextMenu>
      </tbody>
    </table>
  </div>
</template>

<style scoped src="./program-table.css"></style>

<script setup lang="ts">
/**
 * Skills for the next message. Opening the menu asks the vault's library
 * for the skills that fit what is on screen (module and open objects)
 * and lists every skill that is on; picking one attaches it to the draft
 * as a `skill` reference chip (picking it again removes it), so the agent
 * receives its id and loads it itself, within its own grants. The menu
 * stays open for several picks. The button counts the picked skills.
 */

import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { SkillSuggestion, SkillSummary } from '@/api/skillTypes'
import { t } from '@/i18n'
import { useAgentComposerStore } from '@/stores/agentComposer'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { useWorkspaceContextStore } from '@/stores/workspaceContext'
import { skillLibrary } from '@/utils/skills/library'

type Pickable = Pick<SkillSummary, 'id' | 'name' | 'summary'>

interface Props {
  compact?: boolean
}

withDefaults(defineProps<Props>(), {
  compact: false,
})

const composer = useAgentComposerStore()
const vaults = useVaultsStore()
const workspace = useWorkspaceContextStore()
const ui = useUiStore()
const router = useRouter()

const suggested = ref<SkillSuggestion[]>([])
const enabled = ref<SkillSummary[]>([])
const loading = ref<boolean>(false)

const picked = computed<Set<string>>(() => new Set(composer.draft.refs.filter((item) => item.kind === 'skill').map((item) => String(item.id))))
const others = computed<SkillSummary[]>(() => enabled.value.filter((item) => !suggested.value.some((hint) => hint.id === item.id)))

/**
 * What is on screen, in the words the skill ranking understands.
 */
function context() {
  const shown = workspace.context
  const module = (shown.module ?? '').split('/')[0]?.replace(/[^a-z_-]/g, '') || undefined
  const objects = [...(shown.open ?? []), ...(shown.selection?.refs ?? [])]
    .filter((item) => typeof item.id === 'number')
    .slice(0, 10)
    .map((item) => ({ kind: item.kind, id: item.id as number }))

  return { module, objects, limit: 5 }
}

async function load(open: boolean): Promise<void> {
  const vault = vaults.activeId

  if (!open || vault === null) {
    return
  }

  loading.value = true

  try {
    const library = skillLibrary(vault)
    const [hints, page] = await Promise.all([library.suggest(context()), library.list({ enabled: true })])

    suggested.value = hints.items
    enabled.value = page.items
  } catch (error) {
    ui.fail(error)
  } finally {
    loading.value = false
  }
}

function toggle(skill: Pickable): void {
  if (picked.value.has(skill.id)) {
    composer.detach({ kind: 'skill', id: skill.id })
  } else {
    composer.attach([{ kind: 'skill', id: skill.id, label: skill.name }])
  }
}

function manage(): void {
  void router.push('/skills')
}
</script>

<template>
  <DropdownMenu @update:open="load">
    <DropdownMenuTrigger as-child :disabled="vaults.activeId === null">
      <button type="button" class="p-skill-pick" :class="{ 'is-on': picked.size }" :aria-label="t('agent.skills.aria')" :title="t('agent.skills.aria')">
        <PIcon name="skill" :size="14" />
        <span v-if="!compact" class="p-skill-pick__label">{{ t('agent.skills.button') }}</span>
        <span v-if="picked.size" class="p-skill-pick__count">{{ picked.size }}</span>
      </button>
    </DropdownMenuTrigger>

    <DropdownMenuContent align="end" side="top" :side-offset="6" class="w-80">
      <p v-if="loading && !enabled.length" class="p-skill-pick__quiet" role="status">{{ t('agent.skills.loading') }}</p>

      <template v-else>
        <template v-if="suggested.length">
          <DropdownMenuLabel class="p-skill-pick__heading">{{ t('agent.skills.suggested') }}</DropdownMenuLabel>
          <DropdownMenuItem v-for="item in suggested" :key="`s-${item.id}`" class="p-skill-pick__item" @select.prevent="toggle(item)">
            <span class="p-skill-pick__text">
              <strong>{{ item.name }}</strong>
              <span>{{ item.summary }}</span>
            </span>
            <PIcon v-if="picked.has(item.id)" name="check" :size="13" />
          </DropdownMenuItem>
        </template>

        <template v-if="others.length">
          <DropdownMenuSeparator v-if="suggested.length" />
          <DropdownMenuLabel class="p-skill-pick__heading">{{ t('agent.skills.all') }}</DropdownMenuLabel>
          <DropdownMenuItem v-for="item in others" :key="`a-${item.id}`" class="p-skill-pick__item" @select.prevent="toggle(item)">
            <span class="p-skill-pick__text">
              <strong>{{ item.name }}</strong>
              <span>{{ item.summary }}</span>
            </span>
            <PIcon v-if="picked.has(item.id)" name="check" :size="13" />
          </DropdownMenuItem>
        </template>

        <p v-if="!suggested.length && !others.length" class="p-skill-pick__quiet">{{ t('agent.skills.none') }}</p>
      </template>

      <DropdownMenuSeparator />
      <DropdownMenuItem class="p-skill-pick__manage" @select="manage">
        <PIcon name="settings" :size="13" />
        {{ t('agent.skills.manage') }}
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>

<style scoped>
.p-skill-pick {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 8px;
  border-radius: 7px;
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-skill-pick:hover:not(:disabled) {
  background: var(--hover);
  color: var(--fg);
}

.p-skill-pick.is-on {
  color: var(--accent);
}

.p-skill-pick__count {
  display: inline-grid;
  place-items: center;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 8px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
  color: var(--accent-text);
  background: var(--accent);
}

.p-skill-pick__heading {
  font-size: 11px;
  color: var(--fg-faint);
}

.p-skill-pick__item {
  align-items: flex-start;
}

.p-skill-pick__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.p-skill-pick__text strong {
  font-size: 13px;
  font-weight: 600;
  color: var(--fg);
}

.p-skill-pick__text span {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: 11.5px;
  line-height: 1.4;
  color: var(--fg-faint);
}

.p-skill-pick__quiet {
  margin: 0;
  padding: 10px 8px;
  font-size: 12.5px;
  color: var(--fg-faint);
}

.p-skill-pick__manage {
  gap: 8px;
  font-size: 12.5px;
  color: var(--fg-muted);
}
</style>

<script setup lang="ts">
/**
 * Top of a skill: category and id, the name and summary, version, author
 * and where it lives (with what it overrides), the on switch (for one
 * vault in a vault's view), and the actions: customize or copy into the
 * vault, export, delete (owned skills, confirmed in place) and new.
 * Below, a quiet row of figures.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import type { Skill, SkillLibrary } from '@/api/skillTypes'
import { t } from '@/i18n'

interface Props {
  skill:    Skill
  category: string
  library:  SkillLibrary
  busy:     boolean
}

const props = defineProps<Props>()

const confirming = defineModel<boolean>('confirming', { required: true })

const emit = defineEmits<{
  toggle:    [enabled: boolean]
  customize: []
  vault:     []
  export:    []
  remove:    []
  create:    []
}>()

const owned = computed<boolean>(() => props.skill.scope !== 'builtin')
const forVault = computed<boolean>(() => props.library !== null && props.skill.scope !== 'vault')

const overrides = computed<string>(() =>
  props.skill.shadows.length ? t('skills.hero.overrides', { scopes: props.skill.shadows.map((scope) => t(`skills.scopeWord.${scope}`)).join(', ') }) : '')

const figures = computed(() => [
  { label: t('skills.figures.checks'),   value: props.skill.checklist.length },
  { label: t('skills.figures.sections'), value: props.skill.section_bodies.length },
  { label: t('skills.figures.versions'), value: props.skill.version_count },
  { label: t('skills.figures.grants'),   value: props.skill.requires_grants.length },
])
</script>

<template>
  <header class="p-skill-hero">
    <div class="p-skill-hero__top">
      <div class="p-skill-hero__text">
        <span class="p-skill-hero__eyebrow">{{ category }} · {{ skill.id }}</span>
        <h1>{{ skill.name }}</h1>
        <p class="p-skill-hero__summary">{{ skill.summary }}</p>
        <p class="p-skill-hero__meta">
          <span class="p-skill-hero__mono">v{{ skill.version }}</span>
          <span class="p-skill-hero__dot" />
          <span>{{ t('skills.hero.by', { author: skill.author }) }}</span>
          <span class="p-skill-hero__dot" />
          <span :class="{ 'is-own': owned }">{{ t(`skills.scope.${skill.scope}`) }}</span>
          <template v-if="overrides"><span class="p-skill-hero__dot" /><span>{{ overrides }}</span></template>
        </p>
      </div>

      <Transition name="p-skill-hero-swap" mode="out-in">
        <div v-if="confirming" key="confirm" class="p-skill-hero__actions">
          <span class="p-skill-hero__confirm">{{ t('skills.hero.confirm') }}</span>
          <PButton variant="ghost" :disabled="busy" @click="confirming = false">{{ t('skills.hero.keep') }}</PButton>
          <button type="button" class="p-skill-hero__danger" :disabled="busy" @click="emit('remove')">{{ t('skills.hero.confirmYes') }}</button>
        </div>

        <div v-else key="actions" class="p-skill-hero__actions">
          <label class="p-skill-hero__on">
            <PToggle :model-value="skill.enabled" :disabled="busy" :aria-label="t('skills.hero.toggle')" @update:model-value="(value: boolean) => emit('toggle', value)" />
            <span>
              {{ skill.enabled ? t('skills.hero.on') : t('skills.hero.off') }}
              <small v-if="forVault">{{ t('skills.hero.inVault') }}</small>
            </span>
          </label>
          <PButton v-if="skill.scope === 'builtin'" variant="ghost" :disabled="busy" @click="emit('customize')">
            <template #icon><PIcon name="copy" :size="12" /></template>
            {{ t('skills.hero.customize') }}
          </PButton>
          <PButton v-if="forVault" variant="ghost" :disabled="busy" @click="emit('vault')">
            <template #icon><PIcon name="vault" :size="12" /></template>
            {{ t('skills.hero.copyToVault') }}
          </PButton>
          <PButton variant="ghost" @click="emit('export')">
            <template #icon><PIcon name="download" :size="12" /></template>
            {{ t('skills.hero.export') }}
          </PButton>
          <PButton v-if="owned" variant="ghost" @click="confirming = true">{{ t('skills.hero.delete') }}</PButton>
          <PButton variant="primary" @click="emit('create')">
            <template #icon><PIcon name="plus" :size="12" /></template>
            {{ t('skills.hero.new') }}
          </PButton>
        </div>
      </Transition>
    </div>

    <p v-if="forVault && !skill.library_enabled" class="p-skill-hero__note">{{ t('skills.hero.offInLibrary') }}</p>

    <dl class="p-skill-hero__figures">
      <div v-for="figure in figures" :key="figure.label">
        <dt>{{ figure.label }}</dt>
        <dd>{{ figure.value }}</dd>
      </div>
    </dl>
  </header>
</template>

<style scoped>
.p-skill-hero {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.p-skill-hero__top {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.p-skill-hero__text {
  min-width: 0;
  max-width: 720px;
}

.p-skill-hero__eyebrow {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-skill-hero h1 {
  margin: 4px 0 0;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.15;
}

.p-skill-hero__summary {
  margin: 8px 0 0;
  font-size: 14px;
  line-height: 1.55;
  color: var(--fg-muted);
}

.p-skill-hero__meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin: 10px 0 0;
  font-size: 12.5px;
  color: var(--fg-subtle);
}

.p-skill-hero__meta .is-own {
  font-weight: 600;
  color: var(--accent);
}

.p-skill-hero__mono {
  font-family: var(--font-mono);
  font-size: 12px;
}

.p-skill-hero__dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--fg-faint);
}

.p-skill-hero__actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.p-skill-hero__on {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-right: 6px;
  font-size: 12.5px;
  color: var(--fg-muted);
  cursor: pointer;
}

.p-skill-hero__on small {
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-skill-hero__confirm {
  max-width: 300px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--fg-subtle);
}

.p-skill-hero__danger {
  height: 30px;
  padding: 0 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--on-solid);
  background: var(--danger-solid);
}

.p-skill-hero__note {
  margin: -10px 0 0;
  font-size: 12px;
  color: var(--warn);
}

.p-skill-hero__figures {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 140px));
  gap: 4px;
  margin: 0;
}

.p-skill-hero__figures div {
  padding: 4px 16px 4px 0;
}

.p-skill-hero__figures dt {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-skill-hero__figures dd {
  margin: 4px 0 0;
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--fg);
}

.p-skill-hero-swap-enter-active,
.p-skill-hero-swap-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease-out);
}

.p-skill-hero-swap-enter-from,
.p-skill-hero-swap-leave-to {
  opacity: 0;
  transform: translateX(6px);
}
</style>

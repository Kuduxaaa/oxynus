<script setup lang="ts">
/**
 * Workstation settings that are not tied to one module, in sections
 * chosen with `?section=`: Privacy (who sees captured secrets) and
 * Connections (MCP tokens, external agents, permissions, activity).
 * Proxy listener and TLS settings stay in the Proxy module.
 */

import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PSettingsPrivacy from '@/components/settings/PSettingsPrivacy.vue'
import PConnSection from '@/components/settings/connections/PConnSection.vue'
import { SECTIONS, type SettingsSection, sectionOf } from '@/utils/settingsSections'

const route = useRoute()
const router = useRouter()

const section = computed<SettingsSection>(() => sectionOf(route.query.section))
const entry = computed(() => SECTIONS.find((item) => item.key === section.value)!)
const create = computed<boolean>(() => route.query.new === '1')

/**
 * Open a section, optionally with the new-token composer.
 */
function go(next: SettingsSection, withComposer = false): void {
  void router.push({ path: '/settings', query: next === 'privacy' ? {} : { section: next, ...(withComposer ? { new: '1' } : {}) } })
}

/**
 * Drop the one-shot `new` flag once the composer opened.
 */
function created(): void {
  void router.replace({ path: '/settings', query: { section: section.value } })
}
</script>

<template>
  <PSecondaryNav title="Settings" footer="Saved on the backend">
    <nav class="p-settings-nav" aria-label="Settings sections">
      <template v-for="group in ['General', 'Connections']" :key="group">
        <h3 class="p-settings-nav__group">{{ group }}</h3>

        <PNavRow
          v-for="item in SECTIONS.filter((candidate) => candidate.group === group)"
          :key="item.key"
          :label="item.label"
          :sub="item.sub"
          :active="section === item.key"
          :aria-current="section === item.key ? 'page' : undefined"
          @click="go(item.key)"
        />

        <PNavRow
          v-if="group === 'General'"
          label="Proxy and TLS"
          sub="Listener, CA, upstream"
          @click="router.push({ path: '/proxy', query: { tool: 'settings' } })"
        />
      </template>
    </nav>
  </PSecondaryNav>

  <PMainPanel>
    <header class="p-settings-head">
      <div class="p-settings-head__inner">
        <h1>{{ entry.group === 'Connections' ? 'Connections' : 'Settings' }}</h1>
        <p v-if="entry.group === 'General'">Phantom masks captured credentials on screen. Here you decide what leaves the screen.</p>
        <p v-else>How external AI agents reach this workstation, what each may do, and what they did.</p>
      </div>
    </header>

    <div class="p-settings-view">
      <section class="p-settings-view__section">
        <h2 v-if="section === 'privacy'" class="p-settings-view__label">{{ entry.label }}</h2>
        <PSettingsPrivacy v-if="section === 'privacy'" />
        <PConnSection v-else :section="section" :create="create" @go="go" @created="created" />
      </section>
    </div>
  </PMainPanel>
</template>

<style scoped>
.p-settings-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.p-settings-nav__group {
  margin: 12px 8px 4px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-settings-nav__group:first-child {
  margin-top: 2px;
}

.p-settings-head {
  flex-shrink: 0;
  box-shadow: inset 0 -1px 0 var(--line-soft);
}

.p-settings-head__inner {
  max-width: 880px;
  margin: 0 auto;
  padding: 26px 28px 20px;
}

.p-settings-head h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--fg);
}

.p-settings-head p {
  margin: 6px 0 0;
  font-size: 13.5px;
  color: var(--fg-subtle);
}

.p-settings-view {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
}

.p-settings-view__section {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 880px;
  margin: 0 auto;
  padding: 24px 28px 96px;
}

.p-settings-view__label {
  margin: 0;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}
</style>

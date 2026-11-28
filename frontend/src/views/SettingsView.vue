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
    <div class="p-settings-view">
      <header class="p-settings-view__head">
        <h1>{{ entry.group === 'Connections' ? 'Connections' : 'Settings' }}</h1>
        <p v-if="entry.group === 'General'">Phantom masks captured credentials on screen. Here you decide what leaves the screen.</p>
        <p v-else>How external AI agents reach this workstation, what each may do, and what they did.</p>
      </header>

      <section class="p-settings-view__section">
        <h2 v-if="section === 'privacy'">{{ entry.label }}</h2>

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

.p-settings-view {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.p-settings-view__head,
.p-settings-view__section {
  max-width: 880px;
  margin: 0 auto;
  padding: 0 28px;
}

.p-settings-view__head {
  padding-top: 36px;
  padding-bottom: 8px;
}

.p-settings-view__head h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.p-settings-view__head p {
  margin: 6px 0 0;
  font-size: 13.5px;
  color: var(--fg-subtle);
}

.p-settings-view__section {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding-top: 24px;
  padding-bottom: 120px;
}

.p-settings-view__section > h2 {
  margin: 0;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}
</style>

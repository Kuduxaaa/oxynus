<script setup lang="ts">
/**
 * Workstation settings that are not tied to one module, chosen with
 * `?section=`: Privacy (what leaves the screen of captured secrets) and
 * AI & Agents (every model provider and external agent, their access
 * and activity, in one module with its own tabs). Proxy listener and
 * TLS settings stay in the Proxy module; the sidebar links there.
 *
 * Addresses of the earlier Connections pages are rewritten to the tab
 * that now holds them (`utils/settingsSections.ts`).
 */

import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PIcon from '@/components/atoms/PIcon.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PSettingsPrivacy from '@/components/settings/PSettingsPrivacy.vue'
import PAiModule from '@/components/settings/ai/PAiModule.vue'
import { type AiTab, SECTIONS, type SettingsSection, isLegacy, placeOf, queryOf } from '@/utils/settingsSections'

const route = useRoute()
const router = useRouter()

const place = computed(() => placeOf(route.query))

const GROUPS = [
  { key: 'General', label: 'General' },
  { key: 'AI', label: 'Intelligence' },
] as const

/**
 * Open a section, or a tab of AI & Agents.
 */
function go(section: SettingsSection, tab: AiTab = 'overview'): void {
  void router.push({ path: '/settings', query: queryOf(section, tab) })
}

/**
 * Drop the one-shot Add flag once the composer opened.
 */
function opened(): void {
  void router.replace({ path: '/settings', query: queryOf(place.value.section, place.value.tab) })
}

watch(() => route.query, (query) => {
  if (isLegacy(query)) {
    const next = placeOf(query)

    void router.replace({ path: '/settings', query: { ...queryOf(next.section, next.tab), ...(next.add ? { new: next.add } : {}) } })
  }
}, { immediate: true })
</script>

<template>
  <PSecondaryNav title="Settings" footer="Saved on the backend">
    <nav class="p-settings-nav" aria-label="Settings sections">
      <template v-for="group in GROUPS" :key="group.key">
        <h3 class="p-settings-nav__group">{{ group.label }}</h3>

        <PNavRow
          v-for="item in SECTIONS.filter((candidate) => candidate.group === group.key)"
          :key="item.key"
          :label="item.label"
          :sub="item.sub"
          :active="place.section === item.key"
          :aria-current="place.section === item.key ? 'page' : undefined"
          @click="go(item.key)"
        >
          <template #leading><PIcon :name="item.icon" :size="15" /></template>
        </PNavRow>

        <PNavRow
          v-if="group.key === 'General'"
          label="Proxy & TLS"
          sub="Listener, CA, upstream · in Proxy"
          @click="router.push({ path: '/proxy', query: { tool: 'settings' } })"
        >
          <template #leading><PIcon name="proxy" :size="15" /></template>
          <template #trailing><PIcon name="external" :size="12" /></template>
        </PNavRow>
      </template>
    </nav>
  </PSecondaryNav>

  <PMainPanel>
    <div v-if="place.section === 'privacy'" class="p-page p-settings-page">
      <header class="p-page__head p-page__head--rule">
        <div class="p-settings-head">
          <h1>Privacy</h1>
          <p>Phantom masks captured credentials on screen. Here you decide what AI agents, downloads and exports receive.</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsPrivacy />
      </div>
    </div>

    <PAiModule v-else :tab="place.tab" :add="place.add" @tab="(tab) => go('ai', tab)" @opened="opened" />
  </PMainPanel>
</template>

<style scoped>
.p-settings-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.p-settings-nav__group {
  margin: 14px 8px 4px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-settings-nav__group:first-child {
  margin-top: 2px;
}

.p-settings-page {
  --page-width: 880px;
}

.p-settings-head h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--fg);
}

.p-settings-head p {
  margin: 6px 0 0;
  font-size: 13px;
  line-height: 1.55;
  color: var(--fg-subtle);
}
</style>

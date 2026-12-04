<script setup lang="ts">
/**
 * Workstation settings that are not tied to one module, chosen with
 * `?section=`: Privacy (what leaves the screen of captured secrets),
 * Appearance (theme and language, kept on this device), Diagnostics
 * (the state of every component of the running workstation), Plugins
 * (install, consent, disable, pin, uninstall), Webhooks (signed event
 * deliveries with their log) and AI & Agents (every model provider and external agent, their access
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
import PSettingsAppearance from '@/components/settings/PSettingsAppearance.vue'
import PSettingsDiagnostics from '@/components/settings/PSettingsDiagnostics.vue'
import PSettingsUsage from '@/components/settings/PSettingsUsage.vue'
import PSettingsEnvironments from '@/components/settings/PSettingsEnvironments.vue'
import PSettingsScanDefaults from '@/components/settings/PSettingsScanDefaults.vue'
import PSettingsPlugins from '@/components/settings/PSettingsPlugins.vue'
import PPluginPublishers from '@/components/settings/PPluginPublishers.vue'
import PPluginCatalogs from '@/components/settings/PPluginCatalogs.vue'
import PSettingsWebhooks from '@/components/settings/webhooks/PSettingsWebhooks.vue'
import PSettingsPrivacy from '@/components/settings/PSettingsPrivacy.vue'
import PAiModule from '@/components/settings/ai/PAiModule.vue'
import { t } from '@/i18n'
import { type AiTab, SECTIONS, type SettingsSection, isLegacy, placeOf, queryOf } from '@/utils/settingsSections'

const route = useRoute()
const router = useRouter()

const place = computed(() => placeOf(route.query))

const GROUPS = [
  { key: 'General', get label() { return t('settings.groups.general') } },
  { key: 'AI',      get label() { return t('settings.groups.ai') } },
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
  <PSecondaryNav :title="t('settings.title')" :footer="t('settings.footer')">
    <nav class="p-settings-nav" :aria-label="t('settings.nav')">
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
          :label="t('settings.sections.proxy')"
          :sub="t('settings.sections.proxySub')"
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
          <h1>{{ t('settings.privacy.title') }}</h1>
          <p>{{ t('settings.privacy.lead') }}</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsPrivacy />
      </div>
    </div>

    <div v-else-if="place.section === 'appearance'" class="p-page p-settings-page">
      <header class="p-page__head p-page__head--rule">
        <div class="p-settings-head">
          <h1>{{ t('settings.appearance.title') }}</h1>
          <p>{{ t('settings.appearance.lead') }}</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsAppearance />
      </div>
    </div>

    <div v-else-if="place.section === 'diagnostics'" class="p-page p-settings-page">
      <header class="p-page__head p-page__head--rule">
        <div class="p-settings-head">
          <h1>{{ t('settings.diagnostics.title') }}</h1>
          <p>{{ t('settings.diagnostics.lead') }}</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsDiagnostics />
        <PSettingsUsage />
      </div>
    </div>

    <div v-else-if="place.section === 'plugins'" class="p-page p-settings-page">
      <header class="p-page__head p-page__head--rule">
        <div class="p-settings-head">
          <h1>{{ t('settings.plugins.title') }}</h1>
          <p>{{ t('settings.plugins.lead') }}</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsPlugins />
        <PPluginPublishers />
        <PPluginCatalogs />
      </div>
    </div>

    <div v-else-if="place.section === 'webhooks'" class="p-page p-settings-page">
      <header class="p-page__head p-page__head--rule">
        <div class="p-settings-head">
          <h1>{{ t('settings.webhooks.title') }}</h1>
          <p>{{ t('settings.webhooks.lead') }}</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsWebhooks />
      </div>
    </div>

    <div v-else-if="place.section === 'scans'" class="p-page p-settings-page">
      <header class="p-page__head p-page__head--rule">
        <div class="p-settings-head">
          <h1>{{ t('settings.scans.title') }}</h1>
          <p>{{ t('settings.scans.lead') }}</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsScanDefaults />
      </div>
    </div>

    <div v-else-if="place.section === 'environments'" class="p-page p-settings-page">
      <header class="p-page__head p-page__head--rule">
        <div class="p-settings-head">
          <h1>{{ t('settings.environments.title') }}</h1>
          <p>{{ t('settings.environments.lead') }}</p>
        </div>
      </header>

      <div class="p-page__body">
        <PSettingsEnvironments />
      </div>
    </div>

    <PAiModule v-else :tab="place.tab" :add="place.add" @tab="(tab) => go('ai', tab)" @opened="opened" />
  </PMainPanel>
</template>

<style scoped>
.p-settings-nav {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.p-settings-nav__group {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 22px 10px 8px;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-settings-nav__group::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--line-soft);
}

.p-settings-nav__group:first-child {
  margin-top: 14px;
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

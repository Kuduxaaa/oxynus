<script setup lang="ts">
/**
 * Default layout with the home page's Kuro sections filled in: the quick
 * start console beside the hero, the pillars and principles below it.
 * Milestone pages get their progress summary above the content; every
 * doc page gets its Markdown actions above the footer. Kuro's own
 * strings follow the page's language, and the language of every page
 * read is remembered for the redirect at the site root. Escape closes
 * the mobile menu.
 */

import { onMounted, watch } from 'vue'
import DefaultTheme from 'vitepress/theme-without-fonts'

import HomeConsole from './components/HomeConsole.vue'
import HomePillars from './components/HomePillars.vue'
import HomePrinciples from './components/HomePrinciples.vue'
import PageMarkdown from './components/PageMarkdown.vue'
import RoadmapMilestoneHeader from './components/roadmap/RoadmapMilestoneHeader.vue'
import { useNavEscape } from './composables/navEscape'
import { useKuro } from './i18n'
import { rememberLanguage } from './i18n/storage'

const { Layout } = DefaultTheme

const { lang, strings } = useKuro()

useNavEscape()

onMounted(() => {
  rememberLanguage(lang.value)
  watch(lang, rememberLanguage)
})
</script>

<template>
  <Layout>
    <template #home-hero-info-before>
      <p class="kuro-eyebrow kuro-hero-eyebrow">
        <span class="kuro-hero-eyebrow__dot" aria-hidden="true" />
        {{ strings.heroEyebrow }}
      </p>
    </template>

    <template #doc-before>
      <RoadmapMilestoneHeader />
    </template>

    <template #doc-footer-before>
      <PageMarkdown />
    </template>

    <template #home-hero-image>
      <HomeConsole />
    </template>

    <template #home-features-after>
      <HomePillars />
      <HomePrinciples />
    </template>
  </Layout>
</template>

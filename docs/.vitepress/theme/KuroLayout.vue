<script setup lang="ts">
/**
 * Default layout with the home page's Kuro sections filled in: the quick
 * start console beside the hero, the pillars and principles below it.
 * Milestone pages get their progress summary above the content; every
 * doc page gets its Markdown actions above the footer.
 */

import DefaultTheme from 'vitepress/theme-without-fonts'

import HomeConsole from './components/HomeConsole.vue'
import HomePillars from './components/HomePillars.vue'
import HomePrinciples from './components/HomePrinciples.vue'
import PageMarkdown from './components/PageMarkdown.vue'
import RoadmapMilestoneHeader from './components/roadmap/RoadmapMilestoneHeader.vue'

const { Layout } = DefaultTheme
</script>

<template>
  <Layout>
    <template #home-hero-info-before>
      <p class="kuro-eyebrow kuro-hero-eyebrow">
        <span class="kuro-hero-eyebrow__dot" aria-hidden="true" />
        Security research workstation · Alpha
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

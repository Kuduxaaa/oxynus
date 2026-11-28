import DefaultTheme from 'vitepress/theme-without-fonts'

import { inBrowser } from 'vitepress'

import type { Theme } from 'vitepress'

import KuroLayout from './KuroLayout.vue'
import RoadmapOverview from './components/roadmap/RoadmapOverview.vue'
import { installCopyGuard } from './copyGuard'

import './styles/index.css'

/**
 * Kuro: the Phantom interface's visual identity applied to the default
 * VitePress theme. Fonts are self-hosted from /fonts, so the variant
 * without Inter is used. `RoadmapOverview` is registered globally because
 * docs/roadmap/index.md uses it as its layout; the copy guard keeps shell
 * prompts out of copied code.
 */
export default {
  extends : DefaultTheme,
  Layout  : KuroLayout,

  enhanceApp({ app }) {
    app.component('RoadmapOverview', RoadmapOverview)

    if (inBrowser) {
      installCopyGuard()
    }
  },
} satisfies Theme

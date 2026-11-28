import { defineLoader } from 'vitepress'

import { buildRoadmap } from '../../roadmap/load'

import type { RoadmapData } from '../../roadmap/types'

declare const data: RoadmapData

export { data }

/**
 * Roadmap data, read at build time from docs/roadmap: every milestone file
 * (m0…m9) with its sections and classified tasks, overall counts, and the
 * newest verification log rows. It is serialised into the page, so the
 * roadmap renders on the server and needs no request in the browser.
 * Edits to those files reload it in dev.
 */
export default defineLoader({
  watch: ['../../../roadmap/m*.md', '../../../roadmap/verification-log.md'],

  load(files: string[]): RoadmapData {
    return buildRoadmap(files)
  },
})

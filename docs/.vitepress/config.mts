import { fileURLToPath } from 'node:url'

import { defineConfig } from 'vitepress'

import { languageClass, shellPrompts } from './config/codeTransformers'
import { head } from './config/head'
import { writeLlmsFiles } from './config/llms'
import { nav } from './config/nav'
import { siteUrl, transformHead, transformPageData } from './config/pageMeta'
import { repoLinks } from './config/repoLinks'
import { roadmapTasks } from './config/roadmapTasks'
import { kuroCode } from './config/shiki'
import { sidebar } from './config/sidebar'

const base       = '/phantom-framework/'
const repository = 'https://github.com/Kuduxaaa/phantom-framework'
const srcDir     = fileURLToPath(new URL('..', import.meta.url))

/**
 * Phantom documentation site.
 *
 * docs/ is the source root and files are served where they live; the Kuro
 * theme in ./theme is dark only, so the appearance toggle is disabled.
 * Raw HTML in Markdown is off because the existing documents use
 * placeholders such as `<id>` in prose. Links to files that are not
 * pages (sources, folders, files outside docs/) go to GitHub instead,
 * so the dead link check stays strict. The chunk warning limit covers
 * the local search index (about 560 kB), which loads only when the search
 * dialog opens. For tools and models, every page also ships as Markdown
 * next to its HTML, with llms.txt and llms-full.txt at the root, canonical
 * and Markdown alternate links in each head, and a sitemap.
 */
export default defineConfig({
  lang            : 'en-US',
  title           : 'Phantom',
  titleTemplate   : ':title · Phantom',
  description     : 'A local-first security research workstation, and a framework for how security research is done.',
  base,
  cleanUrls       : true,
  lastUpdated     : true,
  appearance      : 'force-dark',
  srcExclude      : ['**/node_modules/**', 'examples/**'],
  head            : head(base),

  sitemap: {
    hostname: siteUrl,
  },

  transformPageData,
  transformHead,

  buildEnd: writeLlmsFiles,

  vite: {
    build: {
      chunkSizeWarningLimit: 640,
    },
  },

  markdown: {
    html             : false,
    theme            : kuroCode,
    lineNumbers      : false,
    codeTransformers : [languageClass, shellPrompts],
    config           : (md) => {
      repoLinks(md, { srcDir, repository, branch: 'main', docsPath: 'docs' })
      roadmapTasks(md, repository)
    },
  },

  themeConfig: {
    logo        : { src: '/logo.svg', alt: 'Phantom' },
    siteTitle   : 'Phantom',
    nav,
    sidebar,
    outline     : { level: [2, 3], label: 'On this page' },
    search      : { provider: 'local' },
    socialLinks : [{ icon: 'github', link: repository }],

    editLink: {
      pattern : `${repository}/edit/main/docs/:path`,
      text    : 'Edit this page on GitHub',
    },

    lastUpdated: {
      text          : 'Updated',
      formatOptions : { dateStyle: 'medium' },
    },

    docFooter: {
      prev : 'Previous',
      next : 'Next',
    },

    footer: {
      message  : `Source-available under the <a href="${repository}/blob/main/LICENSE">Phantom Community License 1.0</a>. Versions up to c1138dd remain MIT.`,
      copyright: 'In umbris vigemus.',
    },
  },
})

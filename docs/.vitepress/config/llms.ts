import { mkdirSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'

import type { DefaultTheme, SiteConfig } from 'vitepress'

import { buildRoadmap } from '../roadmap/load'
import { cleanPath, pageMeta, plainText, siteUrl } from './pageMeta'
import { homeMarkdown, roadmapMarkdown } from './llmsPages'

const summary = [
  'Phantom is a local-first security research workstation. It brings an intercepting',
  'proxy, a manual HTTP workspace, a scanner and findings triage, research notes and',
  'reports into one workspace organised around vaults (one per program or engagement),',
  'with scope enforced by the backend for every interface. People and AI agents work in',
  'the same context: the web interface, the REST API and the built-in MCP server share',
  'one service layer. Everything runs on the researcher\'s machine and listens on 127.0.0.1.',
].join(' ')

/**
 * Plain Markdown for one page: frontmatter-driven pages (home, roadmap
 * overview) are rendered from their data, custom containers become
 * blockquotes with a bold title.
 *
 * @param relativePath Page path relative to docs/.
 * @param srcDir       Absolute docs/ path.
 */
export function pageMarkdown(relativePath: string, srcDir: string): string {
  const meta = pageMeta.get(relativePath)

  if (!meta) {
    return ''
  }

  if (relativePath === 'index.md') {
    return homeMarkdown(meta.frontmatter, siteUrl)
  }

  if (relativePath === 'roadmap/index.md') {
    const folder = join(srcDir, 'roadmap')
    const files  = readdirSync(folder).map((file) => join(folder, file))

    return roadmapMarkdown(buildRoadmap(files), siteUrl)
  }

  return containersToQuotes(meta.source).trim() + '\n'
}

/**
 * Rewrite `::: type Title` containers as blockquotes.
 *
 * @param source Markdown without frontmatter.
 */
export function containersToQuotes(source: string): string {
  const out: string[] = []
  let inside          = false
  let inFence         = false

  source.split(/\r?\n/).forEach((line) => {
    if (/^\s*(```|~~~)/.test(line)) {
      inFence = !inFence
    }

    const open = !inFence && /^:::\s*(\w+)\s*(.*)$/.exec(line)

    if (open && !inside) {
      const title = open[2] || open[1].charAt(0).toUpperCase() + open[1].slice(1)

      out.push(`> **${title}**`, '>')
      inside = true

      return
    }

    if (!inFence && inside && /^:::\s*$/.test(line)) {
      inside = false

      return
    }

    out.push(inside ? `> ${line}`.trimEnd() : line)
  })

  return out.join('\n')
}

/**
 * The llms.txt index: title, summary, then every published page grouped
 * like the sidebar, each as an absolute `.md` URL with a one-line note.
 *
 * @param sidebar Sidebar groups from the theme config.
 */
export function llmsIndex(sidebar: DefaultTheme.SidebarItem[]): string {
  const lines = [
    '# Phantom Framework',
    '',
    `> ${summary}`,
    '',
    `Every page is available as Markdown at the URLs below; ${siteUrl}llms-full.txt holds all of them in one file.`,
    '',
    '## Start',
    '',
    entry('index.md', 'Overview'),
  ]

  sidebar.forEach((group) => {
    lines.push('', `## ${group.text}`, '')

    flatten(group.items ?? []).forEach((item) => {
      const relativePath = item.link ? sourcePath(item.link) : ''

      if (pageMeta.has(relativePath)) {
        lines.push(entry(relativePath, item.text ?? ''))
      }
    })
  })

  return lines.join('\n') + '\n'
}

/**
 * Sidebar items in reading order, with nested items after their parent.
 *
 * @param items Items of one sidebar group.
 */
function flatten(items: DefaultTheme.SidebarItem[]): DefaultTheme.SidebarItem[] {
  return items.flatMap((item) => [item, ...flatten(item.items ?? [])])
}

/**
 * One llms.txt list line.
 *
 * @param relativePath Page path relative to docs/.
 * @param label        Link text.
 */
function entry(relativePath: string, label: string): string {
  const description = plainText(pageMeta.get(relativePath)?.description ?? '')

  return `- [${label}](${siteUrl}${relativePath})${description ? `: ${description}` : ''}`
}

/**
 * Source file path for a sidebar link: `/notes` → `notes.md`,
 * `/roadmap/` → `roadmap/index.md`.
 *
 * @param link Sidebar link.
 */
function sourcePath(link: string): string {
  const path = link.replace(/^\//, '')

  return path === '' || path.endsWith('/') ? `${path}index.md` : `${path}.md`
}

/**
 * Write the Markdown copy of every page, llms.txt and llms-full.txt into
 * the build output.
 *
 * @param siteConfig Resolved site config at build end.
 */
export function writeLlmsFiles(siteConfig: SiteConfig): void {
  const sidebar = (siteConfig.site.themeConfig.sidebar ?? []) as DefaultTheme.SidebarItem[]
  const pages   = [...siteConfig.pages].sort()
  const full: string[] = [`# Phantom Framework documentation`, '', `> ${summary}`, '']

  pages.forEach((relativePath) => {
    const markdown = pageMarkdown(relativePath, siteConfig.srcDir)

    if (!markdown) {
      return
    }

    const target = join(siteConfig.outDir, relativePath)

    mkdirSync(dirname(target), { recursive: true })
    writeFileSync(target, markdown)

    full.push('---', '', `Source: ${siteUrl}${cleanPath(relativePath)}`, '', markdown.trim(), '')
  })

  writeFileSync(join(siteConfig.outDir, 'llms.txt'), llmsIndex(sidebar))
  writeFileSync(join(siteConfig.outDir, 'llms-full.txt'), full.join('\n'))
}

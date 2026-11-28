import type { DefaultTheme } from 'vitepress'

/**
 * Top navigation: the introduction, the guides that follow a research
 * session, agents, the reference, the roadmap and how to support Phantom.
 */
export const nav: DefaultTheme.NavItem[] = [
  { text: 'Introduction', link: '/getting-started',   activeMatch: '^/(getting-started|concepts|architecture|README)' },
  { text: 'Guides',       link: '/guides/vaults',     activeMatch: '^/guides/' },
  { text: 'Agents',       link: '/agents/mcp',        activeMatch: '^/agents/' },
  { text: 'Reference',    link: '/reference/models/', activeMatch: '^/(reference|files|design)/' },
  { text: 'Roadmap',      link: '/roadmap/',          activeMatch: '^/roadmap/' },
  { text: 'Support',      link: '/support',           activeMatch: '^/support' },
]

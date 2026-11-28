import type { DefaultTheme } from 'vitepress'

/**
 * Top navigation: the four areas a reader enters through, plus the roadmap.
 */
export const nav: DefaultTheme.NavItem[] = [
  { text: 'Guide',    link: '/getting-started',    activeMatch: '^/(getting-started|README)' },
  { text: 'Proxy',    link: '/PhProxy_Guide',      activeMatch: '^/(PhProxy_Guide|proxy-protocols|capture|har|websocket|repeater|intruder|comparer|decoder)' },
  { text: 'Research', link: '/research-framework', activeMatch: '^/(research-framework|notes|annotations|payloads|assets|reports|models)' },
  { text: 'Agents',   link: '/mcp',                activeMatch: '^/(mcp|agent-|cloud-providers)' },
  { text: 'Roadmap',  link: '/roadmap/',           activeMatch: '^/roadmap/' },
]

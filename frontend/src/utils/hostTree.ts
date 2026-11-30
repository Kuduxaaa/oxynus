/**
 * The Proxy sidebar's hosts as a searchable list or grouped by site: the
 * registrable part of a name (`api.app.example.com` under `example.com`,
 * `shop.example.co.uk` under `example.co.uk`); addresses stay on their
 * own. Groups and hosts are ordered by request count, busiest first.
 */

import type { HostSummary } from '@/api/types'

export interface HostGroup {
  site:     string
  count:    number
  in_scope: boolean
  hosts:    HostSummary[]
}

const SECOND_LEVEL = new Set(['co', 'com', 'org', 'net', 'gov', 'ac', 'edu', 'ne', 'or', 'go'])

/**
 * The site a host belongs to.
 */
export function siteOf(host: string): string {
  const name = host.toLowerCase().replace(/\.$/, '')

  if (/^[\d.]+$/.test(name) || name.includes(':') || !name.includes('.')) {
    return name
  }

  const labels = name.split('.')
  const top = labels.at(-1) ?? ''
  const second = labels.at(-2) ?? ''
  const take = labels.length >= 3 && top.length === 2 && SECOND_LEVEL.has(second) ? 3 : 2

  return labels.slice(-take).join('.')
}

/**
 * Hosts whose name contains every word of a query, busiest first.
 */
export function filterHosts(hosts: HostSummary[], query: string): HostSummary[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)

  return hosts
    .filter((item) => words.every((word) => item.host.toLowerCase().includes(word)))
    .sort((a, b) => b.count - a.count || a.host.localeCompare(b.host))
}

/**
 * Hosts grouped by site, busiest group first.
 */
export function groupHosts(hosts: HostSummary[]): HostGroup[] {
  const groups = new Map<string, HostGroup>()

  for (const item of hosts) {
    const site = siteOf(item.host)
    const group = groups.get(site) ?? { site, count: 0, in_scope: false, hosts: [] }

    group.count += item.count
    group.in_scope ||= item.in_scope
    group.hosts.push(item)
    groups.set(site, group)
  }

  return [...groups.values()]
    .map((group) => ({ ...group, hosts: [...group.hosts].sort((a, b) => b.count - a.count || a.host.localeCompare(b.host)) }))
    .sort((a, b) => b.count - a.count || a.site.localeCompare(b.site))
}

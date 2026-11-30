import { describe, expect, it } from 'vitest'
import type { HostSummary } from '@/api/types'
import { filterHosts, groupHosts, siteOf } from '@/utils/hostTree'

const host = (name: string, count: number, inScope = true): HostSummary => ({ host: name, count, in_scope: inScope }) as HostSummary

describe('host tree', () => {
  it('reads the site of a name', () => {
    expect(siteOf('api.app.example.com')).toBe('example.com')
    expect(siteOf('shop.example.co.uk')).toBe('example.co.uk')
    expect(siteOf('example.com.')).toBe('example.com')
    expect(siteOf('10.0.0.5')).toBe('10.0.0.5')
    expect(siteOf('::1')).toBe('::1')
    expect(siteOf('localhost')).toBe('localhost')
  })

  it('filters by every word and groups busiest first', () => {
    const hosts = [host('a.example.com', 3), host('b.example.com', 5, false), host('cdn.other.net', 4), host('10.0.0.5', 1)]

    expect(filterHosts(hosts, 'example b').map((item) => item.host)).toEqual(['b.example.com'])

    const groups = groupHosts(hosts)

    expect(groups.map((group) => [group.site, group.count, group.in_scope])).toEqual([['example.com', 8, true], ['other.net', 4, true], ['10.0.0.5', 1, true]])
    expect(groups[0].hosts.map((item) => item.host)).toEqual(['b.example.com', 'a.example.com'])
  })
})

// @vitest-environment happy-dom

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Plugin } from '@/api/pluginTypes'
import { pluginMenu } from '@/utils/menus/plugin'
import { mediaMatches } from '@/utils/plugins'
import { placeOf, queryOf } from '@/utils/settingsSections'

const enabled: [string, string[]][] = []

function plugin(fields: Partial<Plugin> = {}): Plugin {
  return {
    id: 1, plugin_id: 'jwt-view', name: 'JWT view', version: '1.1.0', previous_version: '1.0.0', description: 'Decodes tokens.',
    author: 'Phantom', license: 'MIT', homepage: null, sdk: 1, digest: 'a'.repeat(64), size: 900, enabled: false,
    disabled_reason: 'new', pinned: false,
    permissions: [{ id: 'bodies.read', description: 'Read message bodies you open with it, masked unless you reveal them', granted: false }],
    contributions: [{ plugin: 'jwt-view', plugin_name: 'JWT view', kind: 'renderer', id: 'tokens', label: 'JWT', extension: null, media_type: null, extensions: [], media_types: ['application/json'] }],
    failures: 0, last_error: null, last_error_at: null, last_used_at: null, installed_at: new Date().toISOString(), updated_at: new Date().toISOString(),
    ...fields,
  }
}

const listed: Plugin[] = []

vi.mock('@/api/resources', () => ({
  pluginsApi: {
    list: async () => listed,
    contributions: async () => listed.filter((item) => item.enabled).flatMap((item) => item.contributions),
    enable: async (id: string, permissions: string[]) => {
      enabled.push([id, permissions])
      listed.splice(0, listed.length, ...listed.map((item) => (item.plugin_id === id ? { ...item, enabled: true, disabled_reason: null } : item)))

      return listed[0]
    },
  },
}))

const { default: PSettingsPlugins } = await import('@/components/settings/PSettingsPlugins.vue')

describe('plugins in settings', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    enabled.splice(0)
    listed.splice(0, listed.length, plugin(), plugin({ id: 2, plugin_id: 'broken', name: 'Broken', enabled: false, disabled_reason: 'failures', failures: 3, last_error: 'RuntimeError: cannot render', permissions: [{ id: 'reports.read', description: 'Read reports', granted: true }] }))
  })

  it('shows what a new plugin asks for and enables it with exactly those permissions', async () => {
    const wrapper = mount(PSettingsPlugins, { attachTo: document.body })

    await flushPromises()

    const first = wrapper.findAll('article')[0]!

    expect(first.text()).toContain('Waiting for your consent')
    expect(first.text()).toContain('Read message bodies you open with it')
    expect(first.text()).toContain('updated from 1.0.0')

    await first.findAll('button').find((button) => button.text() === 'Grant and enable')!.trigger('click')
    await flushPromises()

    expect(enabled).toEqual([['jwt-view', ['bodies.read']]])
    expect(wrapper.findAll('article')[0]!.text()).toContain('Enabled')

    wrapper.unmount()
  })

  it('explains a plugin disabled after failures with its last error', async () => {
    const wrapper = mount(PSettingsPlugins, { attachTo: document.body })

    await flushPromises()

    const broken = wrapper.findAll('article')[1]!

    expect(broken.text()).toContain('Disabled after failing 3 times in a row')
    expect(broken.text()).toContain('RuntimeError: cannot render')
    expect(broken.text()).not.toContain('It asks to')
    expect(broken.text()).toContain('Enable again')

    wrapper.unmount()
  })
})

describe('plugin helpers', () => {
  it('offers enable or disable, pin or unpin, and uninstall last', () => {
    expect(pluginMenu(plugin()).map((item) => item.id)).toEqual(['enable', 'pin', 'uninstall'])
    expect(pluginMenu(plugin({ enabled: true, pinned: true })).map((item) => item.id)).toEqual(['disable', 'unpin', 'uninstall'])
    expect(pluginMenu(plugin()).at(-1)?.danger).toBe(true)
  })

  it('matches media types exactly or by family', () => {
    expect(mediaMatches('application/json', 'application/json')).toBe(true)
    expect(mediaMatches('text/*', 'text/plain')).toBe(true)
    expect(mediaMatches('text/*', 'application/json')).toBe(false)
    expect(mediaMatches('application/json', 'application/jsonp')).toBe(false)
  })

  it('has its own settings address', () => {
    expect(placeOf({ section: 'plugins' }).section).toBe('plugins')
    expect(queryOf('plugins')).toEqual({ section: 'plugins' })
  })
})

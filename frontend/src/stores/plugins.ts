/**
 * Installed plugins and what the enabled ones contribute
 * (`docs/plugins/index.md`).
 *
 * Settings › Plugins manages them; report export, history import and the
 * message viewer read `contributions` to offer what plugins add. Every
 * change reloads both, so a plugin disabled after failures disappears
 * from the menus at once.
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { pluginsApi } from '@/api/resources'
import type { Plugin, PluginContribution } from '@/api/pluginTypes'
import { useUiStore } from '@/stores/ui'

export const usePluginsStore = defineStore('plugins', () => {
  const ui = useUiStore()

  const plugins = ref<Plugin[]>([])
  const contributions = ref<PluginContribution[]>([])
  const loaded = ref<boolean>(false)
  const loading = ref<boolean>(false)
  const busy = ref<string | null>(null)

  const reportFormats = computed(() => contributions.value.filter((item) => item.kind === 'report_format'))
  const importers = computed(() => contributions.value.filter((item) => item.kind === 'importer'))
  const renderers = computed(() => contributions.value.filter((item) => item.kind === 'renderer'))

  async function load(): Promise<void> {
    loading.value = true

    try {
      const [all, offered] = await Promise.all([pluginsApi.list(), pluginsApi.contributions()])

      plugins.value = all
      contributions.value = offered
      loaded.value = true
    } catch (error) {
      ui.fail(error)
    } finally {
      loading.value = false
    }
  }

  /**
   * Load once; menus call this when they open.
   */
  async function ensure(): Promise<void> {
    if (!loaded.value && !loading.value) {
      await load()
    }
  }

  async function act(pluginId: string, work: () => Promise<unknown>, message: string): Promise<boolean> {
    busy.value = pluginId

    try {
      await work()
      ui.notify(message)

      return true
    } catch (error) {
      ui.fail(error)

      return false
    } finally {
      busy.value = null
      await load()
    }
  }

  async function install(file: File, signature?: File): Promise<Plugin | null> {
    busy.value = 'install'

    try {
      const plugin = await pluginsApi.install(file, signature)

      ui.notify(plugin.enabled ? `Updated ${plugin.name} to ${plugin.version}` : `Installed ${plugin.name} ${plugin.version}; review its permissions to enable it`)

      return plugin
    } catch (error) {
      ui.fail(error)

      return null
    } finally {
      busy.value = null
      await load()
    }
  }

  const enable = (plugin: Plugin) =>
    act(plugin.plugin_id, () => pluginsApi.enable(plugin.plugin_id, plugin.permissions.map((item) => item.id)), `Enabled ${plugin.name}`)

  const disable = (plugin: Plugin) => act(plugin.plugin_id, () => pluginsApi.disable(plugin.plugin_id), `Disabled ${plugin.name}`)

  const pin = (plugin: Plugin, pinned: boolean) =>
    act(plugin.plugin_id, () => pluginsApi.pin(plugin.plugin_id, pinned), pinned ? `Pinned ${plugin.name} to ${plugin.version}` : `${plugin.name} accepts updates`)

  const uninstall = (plugin: Plugin) => act(plugin.plugin_id, () => pluginsApi.uninstall(plugin.plugin_id), `Uninstalled ${plugin.name}`)

  return { plugins, contributions, reportFormats, importers, renderers, loaded, loading, busy, load, ensure, install, enable, disable, pin, uninstall }
})

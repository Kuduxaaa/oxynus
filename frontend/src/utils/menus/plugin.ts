/**
 * The menu of an installed plugin: enable (with consent) or disable, pin
 * or allow updates, uninstall.
 */

import type { Plugin } from '@/api/pluginTypes'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type PluginAction = 'enable' | 'disable' | 'pin' | 'unpin' | 'uninstall'

export function pluginMenu(plugin: Plugin): MenuItem<PluginAction>[] {
  return grouped<PluginAction>(
    [
      plugin.enabled
        ? { id: 'disable', label: t('settings.plugins.disable'), icon: 'pause' }
        : { id: 'enable', label: t('settings.plugins.enable'), icon: 'check' },
    ],
    [
      plugin.pinned
        ? { id: 'unpin', label: t('settings.plugins.unpin'), icon: 'refresh' }
        : { id: 'pin', label: t('settings.plugins.pin'), icon: 'lock' },
    ],
    [{ id: 'uninstall', label: t('settings.plugins.uninstall'), icon: 'trash', danger: true }],
  )
}

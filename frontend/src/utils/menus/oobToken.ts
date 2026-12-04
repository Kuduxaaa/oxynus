/**
 * The menu of an out-of-band callback URL: copy it, show what reached
 * it, forget it.
 */

import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type OobTokenAction = 'copy' | 'open' | 'forget'

export function oobTokenMenu(): MenuItem<OobTokenAction>[] {
  return grouped<OobTokenAction>(
    [
      { id: 'open', label: t('menus.oobToken.open'), icon: 'send', shortcut: '↵' },
      { id: 'copy', label: t('menus.oobToken.copy'), icon: 'copy' },
    ],
    [{ id: 'forget', label: t('menus.oobToken.forget'), icon: 'trash', danger: true, shortcut: 'Del' }],
  )
}

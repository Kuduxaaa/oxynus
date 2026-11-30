/**
 * The menu of one template repository.
 */

import type { TemplateRepository } from '@/api/types'
import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type RepositoryAction = 'check' | 'discard' | 'remove'

export function repositoryMenu(repository: TemplateRepository): MenuItem<RepositoryAction>[] {
  return grouped<RepositoryAction>(
    [
      { id: 'check', label: t('menus.repository.check'), icon: 'refresh' },
      repository.pending !== null && { id: 'discard', label: t('menus.repository.discard'), icon: 'close' },
    ],
    [{ id: 'remove', label: t('menus.repository.remove'), icon: 'trash', danger: true }],
  )
}

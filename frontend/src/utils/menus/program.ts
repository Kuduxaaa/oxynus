/**
 * Menus of the Programs page: a program row (open, refresh scope, watch,
 * open on the provider, open its vault, copy the link) and an account
 * row (check, sync, replace token, remove).
 */

import { t } from '@/i18n'
import type { BountyAccount, BountyProgram } from '@/api/bountyTypes'
import { grouped, type MenuItem } from './types'

export type ProgramAction = 'open' | 'refresh' | 'watch' | 'unwatch' | 'provider' | 'vault' | 'copy'

export type AccountAction = 'check' | 'sync' | 'reports' | 'token' | 'remove' | 'runs'

export function programMenu(program: BountyProgram): MenuItem<ProgramAction>[] {
  return grouped<ProgramAction>(
    [
      { id: 'open', label: t('menus.common.open'), icon: 'shield', shortcut: '↵' },
      { id: 'refresh', label: t('menus.program.refresh'), icon: 'refresh' },
    ],
    [
      program.watched ? { id: 'unwatch', label: t('menus.program.unwatch'), icon: 'star' } : { id: 'watch', label: t('menus.program.watch'), icon: 'star' },
      program.vault_id !== null && { id: 'vault', label: t('menus.program.vault'), icon: 'vault' },
      { id: 'provider', label: t('menus.program.provider'), icon: 'external' },
      { id: 'copy', label: t('menus.program.copy'), icon: 'copy' },
    ],
  )
}

export function accountMenu(account: BountyAccount): MenuItem<AccountAction>[] {
  return grouped<AccountAction>(
    [
      { id: 'sync', label: t('menus.bountyAccount.sync'), icon: 'refresh', disabled: account.status === 'auth_failed' },
      { id: 'reports', label: t('menus.bountyAccount.reports'), icon: 'report', disabled: account.status === 'auth_failed' },
      { id: 'check', label: t('menus.bountyAccount.check'), icon: 'check' },
      { id: 'runs', label: t('menus.bountyAccount.runs'), icon: 'clock', handoff: true },
      { id: 'token', label: t('menus.bountyAccount.token'), icon: 'key', handoff: true },
    ],
    [{ id: 'remove', label: t('menus.bountyAccount.remove'), icon: 'trash', danger: true, handoff: true }],
  )
}

export type InboxAction = 'review' | 'seen'

export function inboxMenu(): MenuItem<InboxAction>[] {
  return grouped<InboxAction>(
    [{ id: 'review', label: t('menus.program.review'), icon: 'shield', shortcut: '↵' }],
    [{ id: 'seen', label: t('menus.program.seen'), icon: 'check' }],
  )
}

export type ExternalReportAction = 'open' | 'activity' | 'copy'

export function reportMenu(): MenuItem<ExternalReportAction>[] {
  return grouped<ExternalReportAction>(
    [{ id: 'open', label: t('menus.program.openReport'), icon: 'external', shortcut: '↵' }, { id: 'activity', label: t('menus.program.reportActivity'), icon: 'clock' }],
    [{ id: 'copy', label: t('menus.program.copyReport'), icon: 'copy' }],
  )
}

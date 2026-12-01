/**
 * The menu of a pending agent approval: approve or deny.
 */

import { t } from '@/i18n'
import { grouped, type MenuItem } from './types'

export type ApprovalAction = 'approve' | 'deny'

export function approvalMenu(): MenuItem<ApprovalAction>[] {
  return grouped<ApprovalAction>(
    [{ id: 'approve', label: t('settings.approvals.approve'), icon: 'check' }],
    [{ id: 'deny', label: t('settings.approvals.deny'), icon: 'close', danger: true }],
  )
}

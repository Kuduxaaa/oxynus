/**
 * Menus of the Workflows page: a workflow row (open, run, dry run,
 * turn on or off, delete), a step card on the canvas (configure,
 * disconnect its inputs, delete) and a run (approve, cancel, resume).
 */

import type { Workflow, WorkflowRun } from '@/api/workflowTypes'
import { grouped, type MenuItem } from './types'

export type WorkflowAction = 'open' | 'run' | 'dry' | 'toggle' | 'delete'

export function workflowMenu(workflow: Workflow): MenuItem<WorkflowAction>[] {
  const runnable = !workflow.problems.length

  return grouped<WorkflowAction>(
    [{ id: 'open', label: 'Open', icon: 'external', shortcut: '↵' }],
    [
      runnable && workflow.enabled && { id: 'run', label: 'Run now', icon: 'play' },
      runnable && { id: 'dry', label: 'Dry run', icon: 'eye' },
      { id: 'toggle', label: workflow.enabled ? 'Turn off' : 'Turn on', icon: workflow.enabled ? 'pause' : 'check' },
    ],
    [{ id: 'delete', label: 'Delete', icon: 'trash', danger: true, shortcut: 'Del' }],
  )
}

export type StepAction = 'configure' | 'disconnect' | 'delete'

export function stepMenu(): MenuItem<StepAction>[] {
  return grouped<StepAction>(
    [{ id: 'configure', label: 'Configure', icon: 'settings', shortcut: '↵' }, { id: 'disconnect', label: 'Disconnect inputs', icon: 'close' }],
    [{ id: 'delete', label: 'Delete step', icon: 'trash', danger: true, shortcut: 'Del' }],
  )
}

export type RunAction = 'approve' | 'cancel' | 'resume'

export function runMenu(run: WorkflowRun): MenuItem<RunAction>[] {
  return grouped<RunAction>(
    [
      run.status === 'awaiting_approval' && { id: 'approve', label: 'Approve the waiting step', icon: 'check' },
      ['failed', 'cancelled'].includes(run.status) && { id: 'resume', label: 'Resume', icon: 'play' },
    ],
    [['queued', 'running', 'awaiting_approval'].includes(run.status) && { id: 'cancel', label: 'Cancel', icon: 'stop', danger: true }],
  )
}

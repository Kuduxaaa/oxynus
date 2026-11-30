import { describe, expect, it } from 'vitest'
import { assigneeCounts, assigneeNames, assigneeOptions, matchesAssignee } from '../findingAssignees'

const items = [{ assignee: 'Nino' }, { assignee: 'nino' }, { assignee: 'Giorgi' }, { assignee: null }, { assignee: '  ' }]

describe('finding assignees', () => {
  it('lists distinct names without case, sorted, keeping the first spelling', () => {
    expect(assigneeNames(items)).toEqual(['Giorgi', 'Nino'])
    expect(assigneeOptions(items)).toEqual(['all', 'unassigned', 'Giorgi', 'Nino'])
  })

  it('matches all, unassigned and a name without case', () => {
    expect(matchesAssignee({ assignee: 'NINO' }, 'Nino')).toBe(true)
    expect(matchesAssignee({ assignee: null }, 'unassigned')).toBe(true)
    expect(matchesAssignee({ assignee: 'Nino' }, 'unassigned')).toBe(false)
    expect(assigneeCounts(items, assigneeOptions(items))).toEqual({ all: 5, unassigned: 1, Giorgi: 1, Nino: 2 })
  })
})

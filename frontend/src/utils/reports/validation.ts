/**
 * Validation results as the studio shows them: per section (the outline
 * dot), and where each issue leads when clicked.
 */

import type { ReportIssue, ReportValidation, SectionKind } from '@/api/reportTypes'

export type IssueLevel = 'error' | 'warning'

export interface SectionIssues {
  errors:   ReportIssue[]
  warnings: ReportIssue[]
}

/**
 * Where an issue is fixed: a section, the details form, the comments,
 * or a missing section to add.
 */
export type IssueTarget =
  | { type: 'section'; id: number }
  | { type: 'details' }
  | { type: 'comments' }
  | { type: 'add'; kind: SectionKind }
  | null

interface SecretPlace {
  section_id: number | null
  count:      number
}

/**
 * The sections an issue concerns: its own section, or for credentials
 * every section they were found in.
 */
export function issueSections(issue: ReportIssue): number[] {
  if (issue.section_id !== null) {
    return [issue.section_id]
  }

  if (issue.code === 'secrets' && Array.isArray(issue.details.sections)) {
    return (issue.details.sections as SecretPlace[]).map((place) => place.section_id).filter((id): id is number => typeof id === 'number')
  }

  return []
}

/**
 * Errors and warnings of each section.
 */
export function issuesBySection(validation: ReportValidation | null): Map<number, SectionIssues> {
  const map = new Map<number, SectionIssues>()

  if (!validation) {
    return map
  }

  for (const issue of [...validation.errors, ...validation.warnings]) {
    for (const id of issueSections(issue)) {
      const entry = map.get(id) ?? { errors: [], warnings: [] }

      ;(issue.level === 'error' ? entry.errors : entry.warnings).push(issue)
      map.set(id, entry)
    }
  }

  return map
}

/**
 * The worst level of a section's issues, or null when it has none.
 */
export function sectionLevel(issues: SectionIssues | undefined): IssueLevel | null {
  if (!issues) {
    return null
  }

  if (issues.errors.length) {
    return 'error'
  }

  return issues.warnings.length ? 'warning' : null
}

/**
 * Where clicking an issue goes.
 */
export function issueTarget(issue: ReportIssue): IssueTarget {
  const sections = issueSections(issue)

  if (sections.length) {
    return { type: 'section', id: sections[0]! }
  }

  if (issue.code === 'missing_metadata') {
    return { type: 'details' }
  }

  if (issue.code === 'open_comments') {
    return { type: 'comments' }
  }

  if (issue.code === 'missing_section' && typeof issue.details.kind === 'string') {
    return { type: 'add', kind: issue.details.kind as SectionKind }
  }

  return null
}

/**
 * The detail fields a `missing_metadata` error names.
 */
export function missingFields(validation: ReportValidation | null): string[] {
  const issue = validation?.errors.find((item) => item.code === 'missing_metadata')

  return Array.isArray(issue?.details.fields) ? (issue.details.fields as string[]) : []
}

/**
 * Validation errors carried by a 409 refusal (export or finalising).
 */
export function refusalErrors(details: unknown): ReportIssue[] | null {
  const errors = (details as { errors?: unknown } | null)?.errors

  return Array.isArray(errors) ? (errors as ReportIssue[]) : null
}

/**
 * How a finding section shows its live finding: the same Markdown the
 * report renders, numbered `F-01`, `F-02`... in report order, with the
 * finding's review state named for the writer.
 */

import type { ReportSection } from '@/api/reportTypes'
import { REJECTED_STATUSES, UNVALIDATED_STATUSES } from './kinds'

const REQUEST_LINE = /^[A-Z]{3,10} \S+ HTTP\/\d(\.\d)?\s*$/

/**
 * A fenced code block that survives fences in the text.
 */
export function fenced(text: string, language = ''): string {
  const longest = Math.max(2, ...(text.match(/`{3,}/g) ?? []).map((run) => run.length))
  const fence = '`'.repeat(longest + 1)

  return `${fence}${language}\n${text.trimEnd()}\n${fence}`
}

/**
 * Steps to reproduce as the report renders them: a raw HTTP request or a
 * curl command becomes a code block, anything else is Markdown.
 */
export function stepsMarkdown(poc: string): string {
  const first = poc.trimStart().split('\n', 1)[0] ?? ''
  const text = poc.replace(/^\n+|\n+$/g, '')

  if (first.startsWith('curl ')) {
    return fenced(text, 'sh')
  }

  if (REQUEST_LINE.test(first)) {
    return fenced(text, 'http')
  }

  return poc.trim()
}

/**
 * The `F-NN` number of each included finding section, in report order.
 */
export function findingNumbers(sections: ReportSection[]): Map<number, string> {
  const numbers = new Map<number, string>()
  let count = 0

  for (const section of [...sections].sort((a, b) => a.position - b.position)) {
    if (section.kind === 'finding' && section.included) {
      count += 1
      numbers.set(section.id, `F-${String(count).padStart(2, '0')}`)
    }
  }

  return numbers
}

export type FindingReview = 'rejected' | 'unvalidated' | 'ok'

/**
 * Whether a finding status blocks the report, needs confirming, or is
 * fine to present.
 */
export function findingReview(status: string): FindingReview {
  const value = status.toLowerCase()

  if (REJECTED_STATUSES.has(value)) {
    return 'rejected'
  }

  return UNVALIDATED_STATUSES.has(value) ? 'unvalidated' : 'ok'
}

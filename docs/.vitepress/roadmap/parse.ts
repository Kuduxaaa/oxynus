import type {
  RoadmapMilestone,
  RoadmapSection,
  RoadmapTask,
  ShippedEntry,
  StatusCounts,
  TaskStatus,
  TextRun,
} from './types'

const titleLine    = /^#\s+(M\d+)\s+[—-]\s+(.+?)\s*$/
const sectionLine  = /^###\s+(\S+)\s+[—-]\s+(.+?)\s*(?:\[([^\]]+)\])?\s*$/
const taskLine     = /^\s*[-*]\s+\[( |x|X)\]\s+(.+)$/
const commitCode   = /`([0-9a-f]{7})`/g
const progressNote = /\*Progress|\(backend|interface\s*\(|uncommitted|\bbackend\s+done\b/i

/**
 * Exactly seven lowercase hex characters: a short commit hash. Longer hex
 * values in the roadmap are Alembic revision ids and are not links.
 */
export const commitPattern = /^[0-9a-f]{7}$/

/**
 * Split a task line into its task text and its delivery note, at the first
 * spaced em dash.
 *
 * @param body Line content after the checkbox.
 */
export function splitNote(body: string): { text: string, note: string } {
  const index = body.indexOf(' — ')

  if (index < 0) {
    return { text: body.trim(), note: '' }
  }

  return { text: body.slice(0, index).trim(), note: body.slice(index + 3).trim() }
}

/**
 * Classify a task from its checkbox and note.
 *
 * @param checked Whether the box is ticked.
 * @param note    Delivery note after the em dash, may be empty.
 * @param body    Whole line content, for commit references without a note.
 */
export function classifyTask(checked: boolean, note: string, body: string): TaskStatus {
  if (checked) {
    return 'done'
  }

  if (progressNote.test(note) || progressNote.test(body)) {
    return 'progress'
  }

  return commitHashes(body).length > 0 ? 'progress' : 'planned'
}

/**
 * Short commit hashes written in backticks, in order, without repeats.
 *
 * @param text Markdown text.
 */
export function commitHashes(text: string): string[] {
  return [...new Set([...text.matchAll(commitCode)].map((match) => match[1]))]
}

/**
 * Plain text and code runs of a Markdown fragment, with emphasis markers
 * and link syntax reduced to their text.
 *
 * @param markdown Inline Markdown.
 */
export function textRuns(markdown: string): TextRun[] {
  const runs: TextRun[] = []

  markdown.split(/(`[^`]*`)/).forEach((part) => {
    if (!part) {
      return
    }

    if (part.startsWith('`') && part.endsWith('`') && part.length > 1) {
      runs.push({ code: true, text: part.slice(1, -1) })

      return
    }

    const text = part
      .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
      .replace(/\*\*|__|\*/g, '')

    runs.push({ code: false, text })
  })

  return runs
}

/**
 * Zeroed status counts.
 */
export function emptyCounts(): StatusCounts {
  return { done: 0, progress: 0, planned: 0, total: 0 }
}

/**
 * Add one task status to a running count.
 *
 * @param counts Counts to update in place.
 * @param status Task status.
 */
export function countTask(counts: StatusCounts, status: TaskStatus): void {
  counts[status] += 1
  counts.total += 1
}

/**
 * Collapse section priorities into a range such as `P0–P2`.
 *
 * @param priorities Section priority labels, for example `P0/P1`.
 */
export function priorityRange(priorities: string[]): string {
  const levels = priorities
    .flatMap((label) => [...label.matchAll(/P(\d)/g)].map((match) => Number(match[1])))
    .sort((a, b) => a - b)

  if (levels.length === 0) {
    return ''
  }

  const low  = levels[0]
  const high = levels[levels.length - 1]

  return low === high ? `P${low}` : `P${low}–P${high}`
}

/**
 * Parse one milestone file.
 *
 * @param source Markdown source.
 * @param path   File path relative to docs/, for example `roadmap/m1-proxy.md`.
 */
export function parseMilestone(source: string, path: string): RoadmapMilestone {
  const sections: RoadmapSection[] = []
  const counts = emptyCounts()

  let id   = ''
  let name = ''

  source.split(/\r?\n/).forEach((line) => {
    const title = titleLine.exec(line)

    if (title) {
      id   = title[1]
      name = title[2]

      return
    }

    const section = sectionLine.exec(line)

    if (section) {
      sections.push({ code: section[1], name: section[2], priority: section[3] ?? '', tasks: [] })

      return
    }

    const task = taskLine.exec(line)

    if (!task) {
      return
    }

    if (sections.length === 0) {
      sections.push({ code: '', name: 'Tasks', priority: '', tasks: [] })
    }

    const checked        = task[1].toLowerCase() === 'x'
    const { text, note } = splitNote(task[2])
    const status         = classifyTask(checked, note, task[2])
    const entry: RoadmapTask = { status, text: textRuns(text), commits: commitHashes(task[2]) }

    sections[sections.length - 1].tasks.push(entry)
    countTask(counts, status)
  })

  return {
    id,
    name,
    path,
    link     : `/en/${path.replace(/\.md$/, '')}`,
    priority : priorityRange(sections.map((section) => section.priority)),
    sections,
    counts,
  }
}

/**
 * Parse the verification log table into shipped entries, newest first.
 *
 * @param source Markdown source of verification-log.md.
 * @param limit  Number of entries to keep.
 */
export function parseShipped(source: string, limit: number): ShippedEntry[] {
  const rows: ShippedEntry[] = []

  source.split(/\r?\n/).forEach((line) => {
    const cells = line.split('|').map((cell) => cell.trim())

    if (cells.length < 4) {
      return
    }

    const commit = /^`([0-9a-f]{7})`$/.exec(cells[1])

    if (commit) {
      rows.push({ commit: commit[1], delivered: textRuns(cells[2]) })
    }
  })

  return rows.reverse().slice(0, limit)
}

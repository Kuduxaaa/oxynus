/**
 * Markdown task items (`- [ ] todo`, `* [x] done`, `1. [ ] step`) and
 * toggling one in place, by its line, without touching anything else.
 */

const TASK = /^(\s*(?:[-*+]|\d+[.)])\s+\[)( |x|X)(\](?:\s|$))/

/**
 * Whether a line is a task item, and if so whether it is done.
 */
export function taskState(line: string): boolean | null {
  const match = TASK.exec(line)

  return match ? match[2] !== ' ' : null
}

/**
 * The body with the task on the given line (0-based) flipped; the body
 * unchanged when that line is not a task item.
 */
export function toggleTask(body: string, line: number): string {
  const lines = body.split('\n')
  const current = lines[line]

  if (current === undefined || taskState(current) === null) {
    return body
  }

  lines[line] = current.replace(TASK, (_all, head: string, mark: string, tail: string) => `${head}${mark === ' ' ? 'x' : ' '}${tail}`)

  return lines.join('\n')
}

/**
 * Done and total task items, for progress labels.
 */
export function taskCounts(body: string): { done: number; total: number } {
  let done = 0
  let total = 0

  for (const line of body.split('\n')) {
    const state = taskState(line)

    if (state !== null) {
      total += 1
      done += state ? 1 : 0
    }
  }

  return { done, total }
}

/**
 * Where a roadmap task stands.
 *
 * `done` is a checked item, `progress` an open item whose note records
 * partial delivery (a Progress note, a commit, backend or interface work),
 * `planned` an open item with nothing delivered yet.
 */
export type TaskStatus = 'done' | 'progress' | 'planned'

/**
 * A run of task text: plain words or an inline code span.
 */
export interface TextRun {
  code : boolean
  text : string
}

/**
 * One `- [ ]` / `- [x]` line of a milestone file.
 */
export interface RoadmapTask {
  status  : TaskStatus
  text    : TextRun[]
  commits : string[]
}

/**
 * A `### CODE — Name [P1]` group of tasks.
 */
export interface RoadmapSection {
  code     : string
  name     : string
  priority : string
  tasks    : RoadmapTask[]
}

/**
 * Task totals by status.
 */
export interface StatusCounts {
  done     : number
  progress : number
  planned  : number
  total    : number
}

/**
 * One milestone file (docs/roadmap/m0…m9-*.md).
 */
export interface RoadmapMilestone {
  id       : string
  name     : string
  link     : string
  path     : string
  priority : string
  sections : RoadmapSection[]
  counts   : StatusCounts
}

/**
 * A row of docs/roadmap/verification-log.md.
 */
export interface ShippedEntry {
  commit    : string
  delivered : TextRun[]
}

/**
 * Everything the roadmap components render, built at build time.
 */
export interface RoadmapData {
  milestones : RoadmapMilestone[]
  counts     : StatusCounts
  shipped    : ShippedEntry[]
  repository : string
}

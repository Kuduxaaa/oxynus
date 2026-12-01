/**
 * Issue tracker names and what each calls its project.
 */

import type { TrackerKind } from '@/api/trackerTypes'

export const TRACKER_NAMES: Record<TrackerKind, string> = {
  github: 'GitHub',
  gitlab: 'GitLab',
  jira:   'Jira',
  linear: 'Linear',
}

export const PROJECT_HINTS: Record<TrackerKind, string> = {
  github: 'owner/repository, for example acme/web',
  gitlab: 'Project path or id, for example acme/web',
  jira:   'Project key, for example SEC',
  linear: 'Team id (Settings › Teams › Copy team id)',
}

/**
 * Whether the tracker reads issue state back (GitHub and GitLab).
 */
export function syncs(kind: TrackerKind): boolean {
  return kind === 'github' || kind === 'gitlab'
}

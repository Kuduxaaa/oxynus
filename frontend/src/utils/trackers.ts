/**
 * Issue tracker names and what each calls its project.
 */

import type { TrackerKind } from '@/api/trackerTypes'

export const TRACKER_NAMES: Record<TrackerKind, string> = {
  github: 'GitHub',
  gitlab: 'GitLab',
  jira:   'Jira',
  linear: 'Linear',
  defectdojo: 'DefectDojo',
  plugin: 'Plugin adapter',
}

export const PROJECT_HINTS: Record<TrackerKind, string> = {
  github: 'owner/repository, for example acme/web',
  gitlab: 'Project path or id, for example acme/web',
  jira:   'Project key, for example SEC',
  linear: 'Team id (Settings › Teams › Copy team id)',
  defectdojo: 'Test ID, the number in the test URL',
  plugin: 'Passed to the plugin, for example the project identifier',
}

/**
 * Whether the tracker reads issue state back (GitHub, GitLab, DefectDojo).
 */
export function syncs(kind: TrackerKind): boolean {
  return kind === 'github' || kind === 'gitlab' || kind === 'defectdojo'
}

/**
 * Whether the tracker needs its site address (Jira, DefectDojo, plugins).
 */
export function needsSite(kind: TrackerKind): boolean {
  return kind === 'jira' || kind === 'defectdojo' || kind === 'plugin'
}

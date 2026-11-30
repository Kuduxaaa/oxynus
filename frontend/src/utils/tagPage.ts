/**
 * Pure helpers for the tag page: where a tag lives, how its annotations
 * split by object kind, how they join the objects they describe, and the
 * links back into History.
 */

import type { Annotation, AnnotationKind } from '@/api/annotationTypes'

export interface TaggedRow<T> {
  annotation: Annotation
  object:     T | null
}

export type ByKind = Record<AnnotationKind, Annotation[]>

/**
 * Route of a tag's page.
 */
export function tagPath(id: number): string {
  return `/tags/${id}`
}

/**
 * History filtered to a tag, optionally with one flow opened.
 */
export function historyLink(tagId: number, flowId?: number): { path: string; query: Record<string, string> } {
  const query: Record<string, string> = { tag: String(tagId) }

  if (flowId !== undefined) {
    query.flow = String(flowId)
  }

  return { path: '/proxy', query }
}

/**
 * Annotations grouped by the kind of object they belong to, order kept.
 */
export function groupByKind(annotations: Annotation[]): ByKind {
  const groups: ByKind = { flow: [], target: [], finding: [], asset: [] }

  for (const annotation of annotations) {
    groups[annotation.object_kind]?.push(annotation)
  }

  return groups
}

/**
 * Join annotations with the objects they describe. An object that is not
 * available (not loaded, or removed meanwhile) keeps its row with
 * `object: null`, so counts stay honest.
 */
export function joinObjects<T extends { id: number }>(annotations: Annotation[], objects: T[]): TaggedRow<T>[] {
  const byId = new Map(objects.map((object) => [object.id, object]))

  return annotations.map((annotation) => ({ annotation, object: byId.get(annotation.object_id) ?? null }))
}

/**
 * The first line of a note, trimmed to a readable length.
 */
export function noteExcerpt(note: string | null, max = 140): string {
  const line = (note ?? '').replace(/\s+/g, ' ').trim()

  return line.length > max ? `${line.slice(0, max - 1).trimEnd()}…` : line
}

/**
 * A positive integer from a route parameter, or null.
 */
export function idParam(value: unknown): number | null {
  const id = Number(Array.isArray(value) ? value[0] : value)

  return Number.isInteger(id) && id > 0 ? id : null
}

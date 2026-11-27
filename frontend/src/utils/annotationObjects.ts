/**
 * Pure helpers for annotations on single objects (targets, findings):
 * the empty state, whether a realtime event concerns an object, and the
 * tag filter carried in a History link.
 */

import type { Annotation, AnnotationEvent, AnnotationKind } from '@/api/annotationTypes'

export interface ObjectAnnotation {
  bookmarked: boolean
  tag_ids:    number[]
  note:       string | null
}

export const EMPTY_ANNOTATION: ObjectAnnotation = { bookmarked: false, tag_ids: [], note: null }

/**
 * The annotation state of one object from a batch read, which leaves out
 * objects that have none.
 */
export function annotationOf(list: Annotation[], id: number): ObjectAnnotation {
  const found = list.find((item) => item.object_id === id)

  return found ? { bookmarked: found.bookmarked, tag_ids: [...found.tag_ids], note: found.note } : { ...EMPTY_ANNOTATION }
}

/**
 * Whether a realtime `annotation.updated` event changed this object.
 */
export function eventTouches(event: AnnotationEvent, kind: AnnotationKind, id: number): boolean {
  return event.kind === kind && (event.ids.includes(id) || event.annotations.some((item) => item.object_id === id))
}

/**
 * Tag ids from a History link query (`?tag=3` or `?tag=3&tag=5`); invalid
 * values are ignored.
 */
export function tagIdsFromQuery(value: unknown): number[] {
  const values = Array.isArray(value) ? value : value === undefined || value === null ? [] : [value]

  return values
    .map((item) => Number(item))
    .filter((item) => Number.isInteger(item) && item > 0)
}

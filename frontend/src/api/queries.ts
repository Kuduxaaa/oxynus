/**
 * Query shapes and small request helpers shared by the endpoint functions
 * in `resources.ts`.
 */

import type { FlowKind } from './websocketTypes'
import type { FindingStatus, Severity, SignatureSource } from './types'

export interface FindingQuery {
  severity?: Severity[]
  status?: FindingStatus[]
  target_id?: number
  search?: string
}

export interface SignatureQuery {
  search?: string
  category?: string
  source?: SignatureSource
  active?: boolean
}

export type FlowSortKey = 'id' | 'method' | 'host' | 'status' | 'size' | 'duration'

export interface FlowQuery {
  before_id?:    number
  sort?:         FlowSortKey
  order?:        'asc' | 'desc'
  sort_value?:   string
  in_scope?:     boolean
  host?:         string | string[]
  method?:       string | string[]
  status_class?: number | number[]
  search?:       string
  tag?:          number[]
  bookmarked?:   boolean
  view_id?:      number
  kind?:         FlowKind
  limit?:        number
}

export interface PayloadListQuery {
  visibility?: 'all' | 'vault' | 'global'
  search?:     string
  category?:   string
  tag?:        string
  archived?:   'exclude' | 'include' | 'only'
}

/**
 * Multipart body with one file in field `file`.
 */
export function fileForm(file: File): FormData {
  const form = new FormData()

  form.append('file', file)

  return form
}

/**
 * HAR import and export shapes (`docs/guides/proxy/har.md`).
 */

export interface HarImportOptions {
  dry_run?:       boolean
  in_scope_only?: boolean
  preview?:       number
  plugin?:        string
  importer?:      string
}

export interface HarImportHost {
  host:     string
  count:    number
  in_scope: boolean
}

export interface HarImportPreviewRow {
  index:          number
  method:         string
  url:            string
  host:           string
  status_code:    number | null
  in_scope:       boolean
  started_at:     string | null
  duration_ms:    number | null
  request_bytes:  number
  response_bytes: number
  mime_type:      string | null
  truncated:      boolean
}

export interface HarImportResult {
  dry_run:          boolean
  entries:          number
  valid:            number
  skipped:          number
  skip_reasons:     Record<string, number>
  skipped_entries:  { index: number; reason: string }[]
  in_scope:         number
  out_of_scope:     number
  imported:         number
  hosts:            HarImportHost[]
  bytes:            number
  body_bytes:       number
  truncated_bodies: number
  redacted_source:  boolean
  creator:          { name?: string; version?: string } | null
  batch:            string | null
  preview:          HarImportPreviewRow[]
}

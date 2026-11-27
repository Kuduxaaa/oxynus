/**
 * Report details and branding: field labels, what a template requires,
 * and the checks the form makes before sending (the backend checks the
 * same rules).
 */

import type { Branding, MetaField, ReportMeta } from '@/api/reportTypes'

export const META_FIELDS: { key: MetaField; label: string; type: 'text' | 'date'; placeholder: string }[] = [
  { key: 'client',     label: 'Client',     type: 'text', placeholder: 'Acme Corp' },
  { key: 'program',    label: 'Program',    type: 'text', placeholder: 'Acme on HackerOne' },
  { key: 'tester',     label: 'Tester',     type: 'text', placeholder: 'Your name or team' },
  { key: 'start_date', label: 'Start date', type: 'date', placeholder: '' },
  { key: 'end_date',   label: 'End date',   type: 'date', placeholder: '' },
  { key: 'version',    label: 'Version',    type: 'text', placeholder: '1.0' },
]

export const MAX_META_CHARS = 200

export const MAX_VERSION_CHARS = 32

export const MAX_FOOTER_CHARS = 500

const ACCENT = /^#[0-9a-f]{6}$/i

const DATE = /^\d{4}-\d{2}-\d{2}$/

const CONTROL = /[\x00-\x1f\x7f]/

/**
 * Whether a colour is accepted as the report accent (`#rrggbb` only).
 */
export function isAccentColor(value: string): boolean {
  return ACCENT.test(value.trim())
}

/**
 * Required fields of a template that are still empty.
 */
export function missingMeta(required: string[], meta: Partial<ReportMeta>): string[] {
  return required.filter((key) => !String(meta[key as MetaField] ?? '').trim())
}

/**
 * Problems of the details form, by field; empty when it can be sent.
 */
export function metaProblems(meta: Partial<ReportMeta>): Partial<Record<MetaField, string>> {
  const problems: Partial<Record<MetaField, string>> = {}

  for (const field of META_FIELDS) {
    const value = String(meta[field.key] ?? '')
    const limit = field.key === 'version' ? MAX_VERSION_CHARS : MAX_META_CHARS

    if (CONTROL.test(value)) {
      problems[field.key] = 'One line only'
    } else if (value.length > limit) {
      problems[field.key] = `At most ${limit} characters`
    } else if (field.type === 'date' && value && !DATE.test(value)) {
      problems[field.key] = 'A date (YYYY-MM-DD)'
    }
  }

  if (!problems.end_date && meta.start_date && meta.end_date && meta.end_date < meta.start_date) {
    problems.end_date = 'Ends before it starts'
  }

  return problems
}

/**
 * Problems of the branding form, by field.
 */
export function brandingProblems(branding: Partial<Branding>): Partial<Record<keyof Branding, string>> {
  const problems: Partial<Record<keyof Branding, string>> = {}
  const accent = (branding.accent_color ?? '').trim()

  if (accent && !isAccentColor(accent)) {
    problems.accent_color = 'A colour as #rrggbb'
  }

  if (CONTROL.test(branding.org_name ?? '') || (branding.org_name ?? '').length > MAX_META_CHARS) {
    problems.org_name = `One line, at most ${MAX_META_CHARS} characters`
  }

  if (CONTROL.test(branding.footer ?? '') || (branding.footer ?? '').length > MAX_FOOTER_CHARS) {
    problems.footer = `One line, at most ${MAX_FOOTER_CHARS} characters`
  }

  return problems
}

/**
 * Form values as the API takes them: trimmed, empty as null.
 */
export function cleanFields<T extends string>(values: Partial<Record<T, string | null>>): Partial<Record<T, string | null>> {
  const clean: Partial<Record<T, string | null>> = {}

  for (const [key, value] of Object.entries(values) as [T, string | null][]) {
    const text = (value ?? '').trim()

    clean[key] = text || null
  }

  return clean
}

/**
 * Human label of a detail field.
 */
export function metaLabel(key: string): string {
  return META_FIELDS.find((field) => field.key === key)?.label ?? key
}

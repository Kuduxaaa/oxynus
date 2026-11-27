/**
 * The signature document as the visual builder edits it.
 *
 * The builder works on the parsed YAML tree itself (`parseYamlDoc`), so
 * every key it does not understand stays in the tree and is written back
 * as it was. `analyseSignature` decides whether the builder may edit a
 * source at all, lists what it keeps without editing, and counts the
 * comments a builder save would remove.
 */

import { emitYaml } from './yamlEmit'
import { Plain, parseYamlDoc, stripComment, type DocValue } from './yamlLite'
import { summarizeSignature } from './signatureSummary'

export type DocMap = { [key: string]: DocValue }

export const EDITABLE_TOP = ['id', 'name', 'version', 'author', 'severity', 'description', 'tags', 'stop-at-first-match', 'requests']
export const EDITABLE_REQUEST = ['method', 'path', 'headers', 'attack', 'payloads', 'matchers-condition', 'redirects', 'matchers', 'extractors']
export const MATCHER_VALUES = { word: 'words', regex: 'regex', status: 'status' } as const
export const MATCHER_KEYS = ['type', 'part', 'words', 'regex', 'status', 'condition', 'negative']
export const EXTRACTOR_KEYS = ['type', 'name', 'part', 'regex', 'group']

export type EditableMatcher = keyof typeof MATCHER_VALUES

export interface SignatureAnalysis {
  doc:      DocMap | null
  lock:     string | null
  comments: number
  kept:     string[]
}

export function isMap(value: DocValue | undefined): value is DocMap {
  return value !== null && value !== undefined && typeof value === 'object' && !Array.isArray(value) && !(value instanceof Plain)
}

/**
 * Text of a scalar; empty for null, missing or structured values.
 */
export function text(value: DocValue | undefined): string {
  return value instanceof Plain ? value.text : typeof value === 'string' ? value : ''
}

/**
 * Texts of a list, or of a single scalar written without a list.
 */
export function texts(value: DocValue | undefined): string[] {
  if (Array.isArray(value)) {
    return value.map((item) => text(item))
  }

  return value === null || value === undefined || isMap(value) ? [] : [text(value)]
}

export function flag(value: DocValue | undefined): boolean {
  return text(value).toLowerCase() === 'true'
}

const SAFE_PLAIN = /^[A-Za-z0-9][A-Za-z0-9 _./()+-]*$/
const NOT_TEXT = /^(?:yes|no|on|off|null|~|0x[0-9a-f]+|0o[0-7]+|\.inf|\.nan)$/i

/**
 * A scalar to store, written like the templates: numbers, flags and
 * simple words unquoted (`GET`, `200`, `true`, `sqli`), anything else as
 * a quoted string. `text` must not be a number or flag when a string is
 * meant; callers pass those only for numeric or boolean fields.
 */
export function toScalar(value: string): DocValue {
  return SAFE_PLAIN.test(value) && !/\s$/.test(value) && !NOT_TEXT.test(value) ? new Plain(value) : value
}

export function matcherEditable(matcher: DocValue): boolean {
  if (!isMap(matcher) || !(text(matcher.type) in MATCHER_VALUES)) {
    return false
  }

  return Object.keys(matcher).every((name) => MATCHER_KEYS.includes(name))
}

export function extractorEditable(extractor: DocValue): boolean {
  return isMap(extractor) && text(extractor.type) === 'regex' && Object.keys(extractor).every((name) => EXTRACTOR_KEYS.includes(name))
}

export function payloadsEditable(request: DocMap): boolean {
  const payloads = request.payloads

  return payloads === undefined || payloads === null || (isMap(payloads) && Object.keys(payloads).length <= 1)
}

function countComments(source: string): number {
  return source.split('\n').filter((line) => line.trim().startsWith('#') || stripComment(line) !== line).length
}

function unsupported(source: string): string | null {
  if (/^\s*(---|\.\.\.)\s*$/m.test(source)) {
    return 'more than one YAML document'
  }

  if (/^\s*(?:-\s+|[^\s#:'"][^:#]*:\s+)[&*!]/m.test(source)) {
    return 'anchors, aliases or tags'
  }

  if (/^\s*(?:-\s+|[^\s#:'"][^:#]*:\s+)\{(?!\})/m.test(source)) {
    return 'inline maps'
  }

  return null
}

function keptFeatures(doc: DocMap): string[] {
  const kept = Object.keys(doc).filter((name) => !EDITABLE_TOP.includes(name))
  const requests = Array.isArray(doc.requests) ? doc.requests : []

  requests.forEach((request, index) => {
    if (!isMap(request)) {
      return
    }

    const label = requests.length > 1 ? `request ${index + 1}: ` : ''

    kept.push(...Object.keys(request).filter((name) => !EDITABLE_REQUEST.includes(name)).map((name) => `${label}${name}`))

    if (!payloadsEditable(request)) {
      kept.push(`${label}several payload sets`)
    }

    for (const matcher of Array.isArray(request.matchers) ? request.matchers : []) {
      if (!matcherEditable(matcher)) {
        kept.push(`${label}${text(isMap(matcher) ? matcher.type : null) || 'unknown'} matcher`)
      }
    }

    for (const extractor of Array.isArray(request.extractors) ? request.extractors : []) {
      if (!extractorEditable(extractor)) {
        kept.push(`${label}${text(isMap(extractor) ? extractor.type : null) || 'unknown'} extractor`)
      }
    }
  })

  return [...new Set(kept)]
}

function same(a: unknown, b: unknown): boolean {
  return JSON.stringify(a, (_key, value) => (value instanceof Plain ? { plain: value.text } : value)) ===
    JSON.stringify(b, (_key, value) => (value instanceof Plain ? { plain: value.text } : value))
}

/**
 * Whether and how the builder can edit a signature source.
 */
export function analyseSignature(source: string): SignatureAnalysis {
  const comments = countComments(source)
  const syntax = unsupported(source)

  if (syntax) {
    return { doc: null, lock: `It uses ${syntax}, which the builder cannot represent.`, comments, kept: [] }
  }

  const doc = parseYamlDoc(source)

  if (!isMap(doc) || !Array.isArray(doc.requests)) {
    return { doc: null, lock: 'It is not a signature with a list of requests yet.', comments, kept: [] }
  }

  const written = emitYaml(doc)

  if (!same(parseYamlDoc(written), doc) || !same(summarizeSignature(written), summarizeSignature(source))) {
    return { doc: null, lock: 'Part of it cannot be written back exactly by the builder.', comments, kept: [] }
  }

  return { doc, lock: null, comments, kept: keptFeatures(doc) }
}

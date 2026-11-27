/**
 * Edits the visual builder makes to the signature document tree.
 *
 * Every helper changes only what it names. Existing keys keep their
 * place, new keys go last, and list items whose text did not change keep
 * their original node, so editing one path does not restyle the others.
 */

import { Plain, type DocValue } from './yamlLite'
import { MATCHER_VALUES, isMap, text, texts, toScalar, type DocMap, type EditableMatcher } from './signatureDoc'

/**
 * Set a scalar; an empty value removes an optional key.
 */
export function setText(map: DocMap, key: string, value: string, optional = false): void {
  if (optional && !value.trim()) {
    delete map[key]
  } else if (text(map[key]) !== value) {
    map[key] = toScalar(value)
  }
}

/**
 * Set a flag; `false` removes an optional key.
 */
export function setFlag(map: DocMap, key: string, value: boolean, optional = true): void {
  if (!value && optional) {
    delete map[key]
  } else {
    map[key] = new Plain(value ? 'true' : 'false')
  }
}

/**
 * Set a list of values, keeping unchanged items as they were written.
 * A key that held one scalar stays a scalar while it has one value.
 */
export function setList(map: DocMap, key: string, values: string[], optional = false): void {
  const old = map[key]
  const items = Array.isArray(old) ? old : old === undefined || old === null ? [] : [old]

  const next = values.map((value, index) => (items[index] !== undefined && text(items[index]) === value ? items[index]! : toScalar(value)))

  if (optional && !next.length) {
    delete map[key]
  } else {
    map[key] = !Array.isArray(old) && old !== undefined && old !== null && next.length === 1 ? next[0]! : next
  }
}

/**
 * Replace a map of headers (or any string map) with the given pairs.
 */
export function setPairs(map: DocMap, key: string, pairs: [string, string][]): void {
  const old = isMap(map[key]) ? (map[key] as DocMap) : {}
  const next: DocMap = {}

  for (const [name, value] of pairs) {
    if (name.trim()) {
      next[name.trim()] = old[name.trim()] !== undefined && text(old[name.trim()]) === value ? old[name.trim()]! : value
    }
  }

  if (Object.keys(next).length) {
    map[key] = next
  } else {
    delete map[key]
  }
}

export function pairs(value: DocValue | undefined): [string, string][] {
  return isMap(value) ? Object.entries(value).map(([name, item]) => [name, text(item)]) : []
}

/**
 * The single payload set of a request (name and values), if any.
 */
export function payloadSet(request: DocMap): { name: string; values: string[] } | null {
  const payloads = request.payloads

  if (!isMap(payloads)) {
    return null
  }

  const [name, values] = Object.entries(payloads)[0] ?? []

  return name === undefined ? { name: 'payload', values: [] } : { name, values: texts(values) }
}

export function setPayloadSet(request: DocMap, name: string, values: string[]): void {
  const current = isMap(request.payloads) ? (request.payloads as DocMap) : {}
  const [oldName] = Object.keys(current)
  const holder: DocMap = { [name]: oldName === undefined ? [] : current[oldName]! }

  setList(holder, name, values)
  request.payloads = holder
}

export function newMatcher(type: EditableMatcher): DocMap {
  return { type: new Plain(type), part: new Plain('body'), [MATCHER_VALUES[type]]: [] }
}

/**
 * Change a matcher's type, renaming its value list in place; values are
 * kept when moving between words and regex, cleared for status codes.
 */
export function setMatcherType(matcher: DocMap, type: EditableMatcher): DocMap {
  const from = MATCHER_VALUES[text(matcher.type) as EditableMatcher]
  const to = MATCHER_VALUES[type]
  const keep = type !== 'status' && from !== 'status'
  const next: DocMap = {}

  for (const [name, value] of Object.entries(matcher)) {
    if (name === 'type') {
      next.type = new Plain(type)
    } else if (name === from) {
      next[to] = keep ? value : []
    } else if (!(type === 'status' && name === 'part')) {
      next[name] = value
    }
  }

  if (!(to in next)) {
    next[to] = []
  }

  return next
}

export function newExtractor(): DocMap {
  return { type: new Plain('regex'), name: new Plain('value'), part: new Plain('body'), group: new Plain('1'), regex: [] }
}

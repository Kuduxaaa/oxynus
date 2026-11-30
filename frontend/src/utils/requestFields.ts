/**
 * Structured editing of a raw HTTP request (the Repeater's Fields view):
 * read the method, path, query parameters and headers out of the raw
 * text, and write edited ones back. Serialization is conservative:
 *
 * - the body is never touched, byte for byte;
 * - the line ending style of the head (CRLF or LF) is kept;
 * - a query parameter that was not edited keeps its exact original text
 *   (its encoding, `+` for spaces, a missing `=`), and an edited one is
 *   percent-encoded;
 * - header names must be HTTP tokens and no value may contain CR, LF or
 *   NUL, so an edit can never inject a header or split the request.
 *
 * Pure functions.
 */

export interface QueryField {
  name:  string
  value: string
  raw?:  string
}

export interface RequestFields {
  method:  string
  path:    string
  version: string
  query:   QueryField[]
  headers: [string, string][]
}

export type FieldsResult = { fields: RequestFields; error: null } | { fields: null; error: string }

const TOKEN = /^[!#$%&'*+.^_`|~0-9A-Za-z-]+$/

const UNSAFE = /[\r\n\0]/

interface Head {
  newline: string
  lines:   string[]
  body:    string
}

function splitHead(raw: string): Head {
  const newline = raw.includes('\r\n') ? '\r\n' : '\n'
  const end = raw.indexOf(`${newline}${newline}`)
  const head = end === -1 ? raw : raw.slice(0, end)
  const body = end === -1 ? '' : raw.slice(end + newline.length * 2)

  return { newline, lines: head.split(newline), body: end === -1 ? '' : body }
}

function decode(text: string): string {
  try {
    return decodeURIComponent(text.replace(/\+/g, ' '))
  } catch {
    return text
  }
}

function parseQuery(query: string): QueryField[] {
  if (!query) {
    return []
  }

  return query.split('&').map((pair) => {
    const equals = pair.indexOf('=')
    const name = equals === -1 ? pair : pair.slice(0, equals)
    const value = equals === -1 ? '' : pair.slice(equals + 1)

    return { name: decode(name), value: decode(value), raw: pair }
  })
}

function serializeQuery(query: QueryField[]): string {
  return query
    .map((field) => {
      const original = field.raw !== undefined ? parseQuery(field.raw)[0] : undefined

      if (original && original.name === field.name && original.value === field.value) {
        return field.raw
      }

      return `${encodeURIComponent(field.name)}=${encodeURIComponent(field.value)}`
    })
    .join('&')
}

/**
 * The editable fields of a raw request, or why it cannot be edited as
 * fields (the raw view still can).
 */
export function readFields(raw: string): FieldsResult {
  const head = splitHead(raw)
  const [line = '', ...headerLines] = head.lines
  const [method = '', target = '', version = 'HTTP/1.1', ...extra] = line.split(' ')

  if (!method || !target || extra.length || !/^HTTP\/\d/i.test(version)) {
    return { fields: null, error: 'The first line must be "METHOD target HTTP/1.1"' }
  }

  const headers: [string, string][] = []

  for (const [index, text] of headerLines.entries()) {
    const colon = text.indexOf(':')

    if (colon <= 0) {
      return { fields: null, error: `Line ${index + 2} is not a "Name: value" header` }
    }

    headers.push([text.slice(0, colon).trim(), text.slice(colon + 1).trim()])
  }

  const mark = target.indexOf('?')

  return {
    fields: {
      method,
      path:    mark === -1 ? target : target.slice(0, mark),
      version,
      query:   mark === -1 ? [] : parseQuery(target.slice(mark + 1)),
      headers,
    },
    error: null,
  }
}

/**
 * Why edited fields cannot be written, or null when they can.
 */
export function fieldsProblem(fields: RequestFields): string | null {
  if (!TOKEN.test(fields.method)) {
    return 'The method must be a single word, such as GET or POST'
  }

  if (!fields.path || /\s/.test(fields.path) || UNSAFE.test(fields.path)) {
    return 'The path cannot be empty or contain spaces'
  }

  for (const [name, value] of fields.headers) {
    if (!TOKEN.test(name)) {
      return `"${name}" is not a valid header name`
    }

    if (UNSAFE.test(value)) {
      return `The value of ${name} cannot contain line breaks`
    }
  }

  for (const field of fields.query) {
    if (!field.name && !field.value) {
      return 'A query parameter needs a name or a value'
    }
  }

  return null
}

/**
 * The raw request with its request line and headers replaced by
 * `fields`; the body and the line ending style are kept.
 *
 * Raises:
 *     Error: The fields would not form a safe request (`fieldsProblem`).
 */
export function writeFields(raw: string, fields: RequestFields): string {
  const problem = fieldsProblem(fields)

  if (problem) {
    throw new Error(problem)
  }

  const { newline, body } = splitHead(raw)
  const query = serializeQuery(fields.query)
  const line = `${fields.method} ${fields.path}${query ? `?${query}` : ''} ${fields.version}`
  const headers = fields.headers.map(([name, value]) => `${name}: ${value}`)

  return [line, ...headers].join(newline) + newline + newline + body
}

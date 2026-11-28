/**
 * HTTP client for the Phantom API.
 *
 * Every request goes through `request`, which serialises JSON, decodes the
 * backend's uniform error body and throws `ApiError`. Components never call
 * `fetch` directly.
 */

export const API_BASE = '/api/v1'

/**
 * Error returned by the API (or by the network).
 */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)

    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

type Query = Record<string, string | number | boolean | null | undefined | Array<string | number>>

interface RequestOptions {
  query?:   Query
  body?:    unknown
  signal?:  AbortSignal
  headers?: Record<string, string>
}

/**
 * Build a query string, skipping empty values and repeating array keys.
 */
function buildQuery(query?: Query): string {
  if (!query) {
    return ''
  }

  const params = new URLSearchParams()

  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null || value === '') {
      continue
    }

    if (Array.isArray(value)) {
      value.forEach((item) => params.append(key, String(item)))
    } else {
      params.append(key, String(value))
    }
  }

  const text = params.toString()

  return text ? `?${text}` : ''
}

/**
 * Turn a failed response into an ApiError.
 */
async function toError(response: Response): Promise<ApiError> {
  try {
    const payload = await response.json()

    if (payload?.error) {
      return new ApiError(response.status, payload.error.code, payload.error.message, payload.error.details)
    }

    if (Array.isArray(payload?.detail)) {
      const first = payload.detail[0]
      const field = Array.isArray(first?.loc) ? first.loc.slice(1).join('.') : ''
      const message = field ? `${field}: ${first.msg}` : String(first?.msg ?? 'Invalid input')

      return new ApiError(response.status, 'invalid_input', message, payload.detail)
    }
  } catch {
    return new ApiError(response.status, 'http_error', response.statusText || 'Request failed')
  }

  return new ApiError(response.status, 'http_error', response.statusText || 'Request failed')
}

/**
 * Perform a JSON request against the API.
 */
export async function request<T>(method: string, path: string, options: RequestOptions = {}): Promise<T> {
  let response: Response

  const json: Record<string, string> = options.body === undefined || options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }

  try {
    response = await fetch(`${API_BASE}${path}${buildQuery(options.query)}`, {
      method,
      signal: options.signal,
      headers: { ...json, ...options.headers },
      body: options.body === undefined ? undefined : options.body instanceof FormData ? options.body : JSON.stringify(options.body),
    })
  } catch (error) {
    if ((error as Error).name === 'AbortError') {
      throw error
    }

    throw new ApiError(0, 'network', 'Cannot reach the Phantom backend')
  }

  if (!response.ok) {
    throw await toError(response)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

/**
 * Check that a download will succeed: read only the status and headers,
 * then cancel the body. Errors become ApiError with the backend message.
 */
export async function probe(url: string): Promise<Headers> {
  const controller = new AbortController()

  let response: Response

  try {
    response = await fetch(url, { signal: controller.signal })
  } catch {
    throw new ApiError(0, 'network', 'Cannot reach the Phantom backend')
  }

  if (!response.ok) {
    throw await toError(response)
  }

  controller.abort()

  return response.headers
}

/**
 * Download a text export (with the API's error handling), for exports
 * the interface renders further, such as a note's HTML and PDF.
 */
export async function fetchText(url: string): Promise<{ text: string; headers: Headers }> {
  let response: Response

  try {
    response = await fetch(url)
  } catch {
    throw new ApiError(0, 'network', 'Cannot reach the Phantom backend')
  }

  if (!response.ok) {
    throw await toError(response)
  }

  return { text: await response.text(), headers: response.headers }
}

export const http = {
  get: <T>(path: string, query?: Query, signal?: AbortSignal) => request<T>('GET', path, { query, signal }),
  post: <T>(path: string, body?: unknown, query?: Query, headers?: Record<string, string>) =>
    request<T>('POST', path, { body: body ?? {}, query, headers }),
  put: <T>(path: string, body?: unknown) => request<T>('PUT', path, { body: body ?? {} }),
  patch: <T>(path: string, body: unknown) => request<T>('PATCH', path, { body }),
  delete: <T = void>(path: string) => request<T>('DELETE', path),
}

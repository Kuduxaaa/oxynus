/**
 * Sign-in to a workstation that has an access token
 * (`docs/reference/access.md`). Plain fetches: they run before the app
 * mounts, and the session lives in an HttpOnly cookie the browser keeps,
 * never in script-readable storage.
 */

import { API_BASE } from './http'

export interface AccessSession {
  required:  boolean
  signed_in: boolean
}

export async function accessSession(): Promise<AccessSession> {
  try {
    const response = await fetch(`${API_BASE}/access/session`, { credentials: 'same-origin' })

    return response.ok ? ((await response.json()) as AccessSession) : { required: false, signed_in: true }
  } catch {
    return { required: false, signed_in: true }
  }
}

/**
 * Send the token; resolves to null on success or the refusal message.
 */
export async function signIn(token: string): Promise<string | null> {
  const response = await fetch(`${API_BASE}/access/session`, {
    method:      'POST',
    credentials: 'same-origin',
    headers:     { 'Content-Type': 'application/json' },
    body:        JSON.stringify({ token }),
  })

  if (response.ok) {
    return null
  }

  const body = (await response.json().catch(() => null)) as { error?: { message?: string } } | null

  return body?.error?.message ?? 'Sign-in failed'
}

export async function signOut(): Promise<void> {
  await fetch(`${API_BASE}/access/session`, { method: 'DELETE', credentials: 'same-origin' })
}

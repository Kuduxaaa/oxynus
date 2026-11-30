/**
 * Session profiles, as returned by `/vaults/{id}/session-profiles`
 * (`docs/guides/session-profiles.md`). Values go in and never come out:
 * reads carry names, scopes and the last four characters of long values.
 */

export type ProfileHealth = 'unknown' | 'healthy' | 'expired' | 'failing'

export interface ProfileCheck {
  method:        'GET' | 'HEAD' | 'POST'
  url:           string
  expect_status: number | null
  expect_text:   string | null
}

export interface SessionProfile {
  id:                number
  vault_id:          number
  name:              string
  role:              string | null
  description:       string | null
  headers:           { name: string; hint: string }[]
  cookies:           { name: string; domain: string; path: string; host_only: boolean; hint: string }[]
  check:             ProfileCheck | null
  health:            ProfileHealth
  health_note:       string | null
  health_checked_at: string | null
  created_at:        string
  updated_at:        string | null
}

export interface SessionProfileInput {
  name:         string
  role?:        string | null
  description?: string | null
  headers?:     { name: string; value: string | null }[]
  cookies?:     { name: string; value: string | null; domain: string; path: string; host_only: boolean }[]
  check?:       ProfileCheck | null
}

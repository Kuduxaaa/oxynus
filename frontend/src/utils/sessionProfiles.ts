/**
 * Session profile drafts for the edit form: a draft starts from a stored
 * profile with every value empty (empty means "keep the stored value"),
 * and becomes the API input on save. Pure functions.
 */

import type { ProfileCheck, SessionProfile, SessionProfileInput } from '@/api/sessionProfileTypes'

export interface HeaderDraft {
  name:  string
  value: string
  kept:  boolean
}

export interface CookieDraft {
  name:      string
  value:     string
  domain:    string
  path:      string
  host_only: boolean
  kept:      boolean
}

export interface ProfileDraft {
  name:        string
  role:        string
  headers:     HeaderDraft[]
  cookies:     CookieDraft[]
  checkUrl:    string
  expect:      string
  expectText:  string
}

export function emptyDraft(): ProfileDraft {
  return { name: '', role: '', headers: [], cookies: [], checkUrl: '', expect: '200', expectText: '' }
}

export function draftOf(profile: SessionProfile): ProfileDraft {
  return {
    name:       profile.name,
    role:       profile.role ?? '',
    headers:    profile.headers.map((item) => ({ name: item.name, value: '', kept: true })),
    cookies:    profile.cookies.map((item) => ({ name: item.name, value: '', domain: item.domain, path: item.path, host_only: item.host_only, kept: true })),
    checkUrl:   profile.check?.url ?? '',
    expect:     profile.check?.expect_status != null ? String(profile.check.expect_status) : '',
    expectText: profile.check?.expect_text ?? '',
  }
}

function checkOf(draft: ProfileDraft): ProfileCheck | null {
  const url = draft.checkUrl.trim()

  if (!url) {
    return null
  }

  return {
    method:        'GET',
    url,
    expect_status: draft.expect.trim() ? Number(draft.expect) : null,
    expect_text:   draft.expectText.trim() || null,
  }
}

/**
 * The API input of a draft; a kept row left empty sends `value: null`,
 * which keeps the stored value.
 */
export function inputOf(draft: ProfileDraft): SessionProfileInput {
  return {
    name:    draft.name.trim(),
    role:    draft.role.trim() || null,
    headers: draft.headers.filter((item) => item.name.trim()).map((item) => ({ name: item.name.trim(), value: item.kept && !item.value ? null : item.value })),
    cookies: draft.cookies.filter((item) => item.name.trim()).map((item) => ({
      name:      item.name.trim(),
      value:     item.kept && !item.value ? null : item.value,
      domain:    item.domain.trim(),
      path:      item.path.trim() || '/',
      host_only: item.host_only,
    })),
    check:   checkOf(draft),
  }
}

/**
 * Why a draft cannot be saved yet, or null.
 */
export function draftProblem(draft: ProfileDraft): string | null {
  if (!draft.name.trim()) return 'Name the account'
  if (draft.headers.some((item) => item.name.trim() && !item.kept && !item.value)) return 'A new header needs a value'
  if (draft.cookies.some((item) => item.name.trim() && (!item.domain.trim() || (!item.kept && !item.value)))) return 'A cookie needs a value and a domain'
  if (draft.checkUrl.trim() && !/^https?:\/\/\S+$/.test(draft.checkUrl.trim())) return 'The check URL must start with http:// or https://'
  if (draft.expect.trim() && !/^[1-5]\d\d$/.test(draft.expect.trim())) return 'The expected status is a number such as 200'

  return null
}

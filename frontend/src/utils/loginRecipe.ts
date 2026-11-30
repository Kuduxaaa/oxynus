/**
 * Helpers of the login recipe editor: steps as the editor shows them
 * (headers as `Name: value` lines) and back, and a blank step.
 */

import type { LoginRecipe, LoginStep } from '@/api/sessionProfileTypes'

export interface StepDraft {
  name:          string
  method:        LoginStep['method']
  url:           string
  headers:       string
  body:          string
  extract:       LoginStep['extract']
  expect_status: string
}

export function blankStep(): StepDraft {
  return { name: '', method: 'POST', url: '', headers: '', body: '', extract: [], expect_status: '200' }
}

export function toDraft(step: LoginStep): StepDraft {
  return {
    name:          step.name ?? '',
    method:        step.method,
    url:           step.url,
    headers:       step.headers.map(([name, value]) => `${name}: ${value}`).join('\n'),
    body:          step.body ?? '',
    extract:       step.extract.map((rule) => ({ ...rule })),
    expect_status: step.expect_status ? String(step.expect_status) : '',
  }
}

/**
 * `Name: value` lines as header pairs; blank lines and lines without a
 * colon are ignored.
 */
export function parseHeaders(text: string): [string, string][] {
  return text
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.includes(':'))
    .map((line) => {
      const at = line.indexOf(':')

      return [line.slice(0, at).trim(), line.slice(at + 1).trim()] as [string, string]
    })
    .filter(([name]) => name.length > 0)
}

export function fromDraft(draft: StepDraft): LoginStep {
  const status = Number.parseInt(draft.expect_status, 10)

  return {
    name:          draft.name.trim() || null,
    method:        draft.method,
    url:           draft.url.trim(),
    headers:       parseHeaders(draft.headers),
    body:          draft.body.length ? draft.body : null,
    extract:       draft.extract.filter((rule) => rule.name.trim() && rule.expr.trim()),
    expect_status: Number.isFinite(status) ? status : null,
  }
}

export function recipeOf(steps: StepDraft[], apply: LoginRecipe['apply'], refresh: string): LoginRecipe {
  const minutes = Number.parseInt(refresh, 10)

  return {
    steps:           steps.map(fromDraft),
    apply:           apply.filter((item) => item.name.trim() && item.template.trim()),
    refresh_minutes: Number.isFinite(minutes) && minutes > 0 ? minutes : null,
  }
}

/**
 * Request ids typed as `#12, 13 #14`.
 */
export function flowIds(text: string): number[] {
  return [...text.matchAll(/\d+/g)].map((match) => Number(match[0])).slice(0, 10)
}

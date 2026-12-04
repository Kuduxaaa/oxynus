/**
 * Match and replace rules of the proxy (`docs/guides/proxy/match-replace.md`).
 */

export type RewriteTarget = 'request' | 'response'

export type RewritePart = 'first_line' | 'header' | 'body'

export interface ReplaceRule {
  id?:           string
  enabled:       boolean
  target:        RewriteTarget
  part:          RewritePart
  match:         string
  replace:       string
  regex:         boolean
  in_scope_only: boolean
  comment:       string
}

export interface ReplaceRulesState {
  rules: Required<ReplaceRule>[]
}

export interface ReplaceSample {
  direction?: RewriteTarget
  method:     string
  url:        string
  headers:    [string, string][]
  status_code?: number
  body?:      string
}

export interface ReplaceTestResult {
  changed:    boolean
  first_line: string
  headers:    [string, string][]
  body:       string
}

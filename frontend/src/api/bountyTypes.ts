/**
 * Bug bounty accounts, programs and scope snapshots
 * (`docs/guides/programs.md`).
 */

export type BountyProvider = 'hackerone' | 'bugcrowd' | 'manual'

export type AccountStatus = 'connected' | 'auth_failed' | 'forbidden' | 'unavailable' | 'unknown' | 'token_expired' | 'token_revoked' | 'api_disabled' | 'unverified' | 'no_scope'

export interface BountyAccount {
  id:             number
  provider:       BountyProvider
  label:          string
  username:       string
  status:         AccountStatus
  status_message: string | null
  capabilities:   string[]
  checked_at:     string | null
  synced_at:      string | null
  created_at:     string | null
  program_count:  number
}

export interface AccountInput {
  provider: BountyProvider
  label:    string
  username: string
  token:    string
}

export interface SyncResult {
  account:  BountyAccount
  added:    number
  updated:  number
  unlisted: number
}

export interface BountyProgram {
  id:               number
  account_id:       number
  provider:         BountyProvider
  provider_id:      string
  handle:           string
  name:             string
  url:              string
  visibility:       'public' | 'private' | 'invited' | 'unknown'
  submissions:      'open' | 'paused' | 'closed' | 'unknown'
  offers_bounties:  boolean | null
  currency:         string | null
  listed:           boolean
  watched:          boolean
  vault_id:         number | null
  fetched_at:       string | null
  scope_fetched_at: string | null
  scope_items:      number
  pending_review:   boolean
  started_at:       string | null
  triage_active:    boolean | null
  fast_payments:    boolean | null
  safe_harbor:      boolean | null
  open_scope:       boolean | null
  bounty_splitting: boolean | null
  my_reports:       number | null
  my_valid_reports: number | null
  my_earned:        number | null
  has_picture?:     boolean
}

export interface ProgramPage {
  items: BountyProgram[]
  total: number
}

export type ProgramFlag = 'safe_harbor' | 'fast_payments' | 'open_scope' | 'triage_active'

export type ProgramSort = 'name' | 'started' | 'reports' | 'earned' | 'scope' | 'synced'

export interface DirectoryQuery {
  search?:      string
  submissions?: string
  bounties?:    boolean
  watched?:     boolean
  account_id?:  number
  visibility?:  string
  listed?:      boolean
  vault?:       boolean
  reported?:    boolean
  flags?:       ProgramFlag[]
  asset_type?:  string
  changed_days?: number
  review?:      boolean
  sort?:        ProgramSort
  order?:       'asc' | 'desc'
  limit?:       number
  offset?:      number
}

export interface BountyProgramDetail extends BountyProgram {
  policy: string | null
  raw:    Record<string, unknown>
  notes?: string | null
  weaknesses?: { name: string; cwe: string | null }[]
  exclusions?: { category: string; details: string | null }[]
}

export interface DisclosedReport {
  title:        string | null
  url:          string | null
  severity:     string | null
  cwe:          string | null
  awarded:      number | null
  disclosed_at: string | null
  substate:     string | null
}

export interface AccountEarnings {
  balance:  number | null
  earnings: { kind: string; amount: number | null; at: string | null; program: string | null }[]
  payouts:  { amount: number | null; at: string | null; status: string | null }[]
  currency: string
}

export interface PolicyVersion {
  id:         number
  program_id: number
  text:       string
  checksum:   string
  fetched_at: string
}

export interface EngagementInput {
  name?:   string
  url?:    string | null
  policy?: string | null
  scope?:  string
  authorization?: { granted_by: string; reference?: string | null; starts_on?: string | null; ends_on?: string | null; note?: string | null }
}

export interface SyncRun {
  id:          number
  account_id:  number
  kind:        'programs' | 'scope' | 'reports'
  program_id:  number | null
  trigger:     string
  outcome:     'ok' | 'partial' | 'failed'
  counts:      Record<string, number>
  error_code:  string | null
  error:       string | null
  drift:       string[]
  started_at:  string
  finished_at: string
}

export interface SavedProgramView {
  id:         number
  name:       string
  query:      DirectoryQuery
  pinned:     boolean
  created_at: string
}

export interface ScopeItem {
  provider_id:  string
  asset_type:   string
  identifier:   string
  in_scope:     boolean
  bounty:       boolean | null
  instruction:  string | null
  max_severity: string | null
  updated_at:   string | null
}

export interface ScopeChange {
  provider_id: string
  identifier:  string
  fields:      Record<string, [unknown, unknown]>
}

export interface ScopeSnapshot {
  id:         number
  program_id: number
  items:      ScopeItem[]
  checksum:   string
  diff:       { added: ScopeItem[]; removed: ScopeItem[]; changed: ScopeChange[]; widened: boolean } | null
  widened:    boolean
  adopted_at: string | null
  seen_at?:   string | null
  fetched_at: string | null
}

export interface ProgramQuery {
  search?:      string
  submissions?: string
  bounties?:    boolean
  watched?:     boolean
  account_id?:  number
}

export interface InboxItem {
  program_id:     number
  program_name:   string
  handle:         string
  vault_id:       number | null
  pending_review: boolean
  snapshot:       ScopeSnapshot
}

export interface ExternalReport {
  id:             number
  account_id:     number
  provider:       BountyProvider
  provider_id:    string
  title:          string
  state:          string
  url:            string
  program_handle: string | null
  severity:       string | null
  reported_at:    string | null
  closed_at:      string | null
  synced_at:      string | null
  finding_ids:    number[]
}

export interface ProgramDashboard {
  program_id:       number
  scope_version:    number
  scope_items:      number
  scope_fetched_at: string | null
  last_change_at:   string | null
  last_change:      { added: number; removed: number; changed: number } | null
  pending_review:   boolean
  notes:            string | null
  vault_id:         number | null
  vault_name:       string | null
  active_testing:   boolean | null
  paused_reason:    string | null
  starts_on:        string | null
  ends_on:          string | null
  daily_budget:     number | null
  targets:          number
  findings:         Record<string, number>
  drafts:           Record<string, number>
  last_activity:    string | null
}

export interface ResearchOverviewRow {
  program_id:    number
  program_name:  string
  provider:      string
  submissions:   string
  vault_id:      number
  vault_name:    string
  last_activity: string | null
  findings:      Record<string, number>
  drafts:        Record<string, number>
  notes:         string | null
}

export interface BountyAnalytics {
  reports:       number
  by_state:      Record<string, number>
  by_severity:   Record<string, number>
  accepted:      number
  duplicates:    number
  earned:        { program: string; provider: string; currency: string; amount: number }[]
  earned_totals: Record<string, number>
}

export interface ReportActivity {
  state:      string | null
  severity:   string | null
  activities: { at: string | null; kind: string; detail: string | null }[]
}

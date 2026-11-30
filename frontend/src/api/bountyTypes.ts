/**
 * Bug bounty accounts, programs and scope snapshots
 * (`docs/guides/programs.md`).
 */

export type BountyProvider = 'hackerone'

export type AccountStatus = 'connected' | 'auth_failed' | 'forbidden' | 'unavailable' | 'unknown'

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
}

export interface BountyProgramDetail extends BountyProgram {
  policy: string | null
  raw:    Record<string, unknown>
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

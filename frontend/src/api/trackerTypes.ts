/**
 * Issue trackers and finding tickets (`docs/guides/trackers.md`).
 */

export type TrackerKind = 'github' | 'gitlab' | 'jira' | 'linear' | 'defectdojo' | 'plugin'

export interface Tracker {
  id:         number
  name:       string
  kind:       TrackerKind
  base_url:   string
  project:    string
  account:    string | null
  issue_type: string | null
  adapter?:   string | null
  labels:     string[]
  token_hint: string
  created_at: string
}

export interface TrackerInput {
  name:            string
  kind:            TrackerKind
  base_url:        string | null
  project:         string
  account:         string | null
  issue_type:      string | null
  adapter?:        string | null
  labels:          string[]
  token:           string
  local_confirmed: boolean
}

export interface TicketDraft {
  tracker_id: number
  title:      string
  body:       string
  labels:     string[]
}

export interface FindingTicket {
  id:           number
  finding_id:   number
  tracker_id:   number | null
  tracker_kind: TrackerKind
  key:          string
  url:          string
  closed:       boolean
  synced_at:    string | null
  created_at:   string
}

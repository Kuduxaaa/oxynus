/**
 * API data transfer types.
 *
 * Mirrors the backend Pydantic schemas (backend/app/schemas). Enum values
 * are the lower-case strings the API returns.
 */

export type Platform = 'hackerone' | 'bugcrowd' | 'intigriti' | 'yeswehack' | 'custom'

export type TargetType = 'web' | 'api' | 'mobile' | 'network' | 'cloud' | 'other'

export type TargetStatus = 'active' | 'archived' | 'blacklisted' | 'vulnerable'

export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'

export type FindingStatus =
  | 'new'
  | 'triaging'
  | 'validated'
  | 'reported'
  | 'accepted'
  | 'resolved'
  | 'duplicate'
  | 'false_positive'
  | 'wont_fix'

export type ScanStatus = 'queued' | 'running' | 'paused' | 'completed' | 'cancelled' | 'failed'

export type SignatureSource = 'builtin' | 'user'

export type FlowSource = 'proxy' | 'replay' | 'import'

export interface ScopeRules {
  in: string[]
  out: string[]
}

export interface VaultStats {
  targets: number
  findings: number
  by_severity: Partial<Record<Severity, number>>
  active_scans: number
  last_activity: string | null
}

export interface Vault {
  id: number
  name: string
  platform: Platform
  target_domain: string
  program_url: string | null
  scope_rules: ScopeRules
  created_at: string | null
  updated_at: string | null
  stats: VaultStats | null
}

export interface VaultInput {
  name: string
  platform?: Platform
  target_domain: string
  program_url?: string | null
  scope_rules?: ScopeRules
}

export interface Target {
  id: number
  vault_id: number | null
  identifier: string
  target_type: TargetType
  status: TargetStatus
  is_wildcard: boolean
  ip_address: string | null
  tech_stack: string[] | null
  risk_score: number
  description: string | null
  last_scanned_at: string | null
  created_at: string | null
  findings_count: number
}

export interface TargetInput {
  identifier: string
  target_type?: TargetType
  description?: string | null
}

export interface TargetPatch {
  target_type?: TargetType
  status?: TargetStatus
  description?: string | null
}

export interface EvidenceMatch {
  url: string | null
  method: string | null
  status_code: number | null
  payload: string | null
  payloads: Record<string, string> | null
  extracted: Record<string, unknown> | null
}

export interface Finding {
  id: number
  target_id: number
  target_identifier: string | null
  scan_id: number | null
  signature_id: number | null
  title: string
  severity: Severity
  status: FindingStatus
  description: string | null
  affected_url: string | null
  affected_parameter: string | null
  poc: string | null
  remediation: string | null
  evidence: { matches?: EvidenceMatch[]; total_matches?: number; signature_id?: string } | null
  cvss_score: string | null
  cwe_id: string | null
  cve_id: string | null
  bounty_amount: number | null
  reported_at: string | null
  created_at: string | null
  updated_at: string | null
}

export interface FindingInput {
  target_id: number
  title: string
  severity: Severity
  description?: string | null
  affected_url?: string | null
  poc?: string | null
  remediation?: string | null
}

export interface FindingPatch {
  status?: FindingStatus
  severity?: Severity
  title?: string
  description?: string | null
  remediation?: string | null
  poc?: string | null
  bounty_amount?: number | null
}

export interface ScanConfig {
  engines: string[]
  crawl: { depth: number; max_pages: number }
  signatures: { ids: string[]; tags: string[]; severities: Severity[] }
  http: { concurrency: number; timeout: number; follow_redirects: boolean; headers: Record<string, string> }
}

export interface Scan {
  id: number
  target_id: number
  target_identifier: string | null
  scan_type: string
  status: ScanStatus
  config: Partial<ScanConfig> & { url?: string }
  result_summary: Record<string, Record<string, unknown> | string[]>
  error_message: string | null
  findings_count: number
  started_at: string | null
  completed_at: string | null
  duration_seconds: number | null
  created_at: string | null
}

export interface ScanLogLine {
  ts: number
  level: 'info' | 'warn' | 'error' | 'finding'
  text: string
}

export interface ScanProgress {
  done: number
  total: number
}

export interface ScanDetail extends Scan {
  log: ScanLogLine[]
  progress: Record<string, ScanProgress>
}

export interface ScanInput {
  target_id: number
  url?: string
  config?: Partial<ScanConfig>
}

export interface EngineInfo {
  name: string
  title: string
  description: string
  consumes: string[]
  produces: string[]
}

export interface Signature {
  id: number
  signature_id: string
  name: string
  severity: Severity
  category: string | null
  tags: string[]
  version: string
  author: string | null
  description: string | null
  is_active: boolean
  source: SignatureSource
  execution_count: number
  success_count: number
  updated_at: string | null
}

export interface SignatureDetail extends Signature {
  template: string
}

export interface ValidationReport {
  valid: boolean
  errors: string[]
  metadata: { id?: string; name?: string; severity?: string; requests?: number; matchers?: number }
}

export interface FlowSummary {
  id: number
  vault_id: number
  source: FlowSource
  method: string
  scheme: string
  host: string
  port: number
  path: string
  query: string | null
  status_code: number | null
  response_size: number
  mime_type: string | null
  duration_ms: number | null
  in_scope: boolean
  error: string | null
  intercepted: boolean
  edited: boolean
  created_at: string | null
  bookmarked?: boolean
  tag_ids?: number[]
  import_batch?: string | null
}

export interface MessageBody {
  encoding: 'utf-8' | 'base64'
  content: string
  size: number
  truncated: boolean
  mime?: string | null
  kind?: 'text' | 'image' | 'binary'
  content_encoding?: string | null
  decoded?: boolean
  decoded_truncated?: boolean
}

export type HeaderPair = [string, string]

export interface FlowDetail extends FlowSummary {
  url: string
  note?: string | null
  http_version: string | null
  request_headers: HeaderPair[]
  request_body: MessageBody | null
  response_headers: HeaderPair[]
  response_body: MessageBody | null
}

export interface HostSummary {
  host: string
  in_scope: boolean
  count: number
}

export interface ReplayInput {
  method: string
  url: string
  headers: HeaderPair[]
  body?: string | null
  timeout?: number
}

export interface ProxyStatus {
  running: boolean
  host: string
  port: number
  bind_host: string
  bind_port: number
  intercepting: boolean
  held: number
  vault_id: number | null
  ca_cert_url: string
  error: string | null
}

export interface ProxyInterface {
  address: string
  label: string
}

export interface ProxySettings {
  host: string
  port: number
  configurable: boolean
  exposed: boolean
  interfaces: ProxyInterface[]
  advertise_host: string | null
  advertise_port: number | null
}

export interface UpstreamTls {
  allow_insecure: boolean
  insecure_hosts: string[]
  ca_bundle:      string | null
  verify_default: boolean
}

export interface UpstreamTlsInput {
  allow_insecure: boolean
  insecure_hosts: string[]
  ca_bundle:      string | null
}

export interface ProxySettingsInput {
  host: string
  port: number
}

export interface SystemInfo {
  name: string
  version: string
  engines: string[]
  proxy: ProxyStatus
}

export interface RealtimeMessage<T = unknown> {
  type: string
  vault_id: number | null
  ts?: number
  data: T
}

export type InterceptDirection = 'request' | 'response'

export interface InterceptItemSummary {
  id: number
  direction: InterceptDirection
  vault_id: number | null
  method: string
  url: string
  scheme: string
  host: string
  port: number
  in_scope: boolean
  status_code: number | null
  body_size: number
  body_editable: boolean
  created_at: string
  expires_at: string
}

export interface RawBody {
  encoding: 'utf-8' | 'base64'
  content: string
  size: number
}

export interface InterceptItemDetail extends InterceptItemSummary {
  http_version: string | null
  reason: string | null
  headers: HeaderPair[]
  body: MessageBody | null
  raw_body: RawBody | null
  request_headers: HeaderPair[]
  request_body: MessageBody | null
}

export interface InterceptOptions {
  enabled: boolean
  requests: boolean
  responses: boolean
  in_scope_only: boolean
  timeout: number
  rules?: InterceptRule[]
}

export type InterceptRuleField = 'host' | 'method' | 'path' | 'url' | 'query' | 'header' | 'status' | 'mime' | 'body'

export type InterceptRuleOperator = 'equals' | 'contains' | 'starts_with' | 'ends_with' | 'wildcard' | 'regex'

export interface InterceptRule {
  id: string
  enabled: boolean
  action: 'include' | 'exclude'
  target: 'request' | 'response' | 'both'
  field: InterceptRuleField
  header_name?: string | null
  operator: InterceptRuleOperator
  value: string
  negate: boolean
  note?: string | null
}

export interface InterceptState extends InterceptOptions {
  held: InterceptItemSummary[]
  rules?: InterceptRule[]
}

export interface InterceptEdit {
  method?: string
  url?: string
  status_code?: number
  reason?: string
  headers?: HeaderPair[]
  body?: string
  body_encoding?: 'utf-8' | 'base64'
}

export interface InterceptReleased {
  id: number
  direction: InterceptDirection
  vault_id: number | null
  decision: 'forward' | 'drop'
  reason: 'user' | 'release' | 'disabled' | 'timeout' | 'stopped' | 'cancelled'
  edited: boolean
}

export type McpRedactionMode = 'redact' | 'reveal'
export type ExportRedactionMode = 'redact' | 'reveal' | 'ask'

export interface RedactionSettings {
  mcp:    { mode: McpRedactionMode; allow_reveal_argument: boolean }
  export: { mode: ExportRedactionMode }
}

export interface RedactionSettingsInput {
  mcp?:    RedactionSettings['mcp']
  export?: RedactionSettings['export']
}

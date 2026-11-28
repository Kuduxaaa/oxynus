/**
 * Types of WebSocket sessions and messages (`docs/guides/proxy/websocket.md`).
 */

export type FlowKind = 'http' | 'websocket'

export type FrameDirection = 'client' | 'server'

export type FrameOpcode = 'text' | 'binary' | 'close' | 'ping' | 'pong'

export interface WsSessionSummary {
  client_frames:  number
  server_frames:  number
  client_bytes:   number
  server_bytes:   number
  stored_bytes:   number
  dropped_frames: number
  extensions:     string | null
  protocol:       string | null
  opened_at:      string | null
  closed_at:      string | null
  close_code:     number | null
  close_reason:   string | null
  closed_by:      FrameDirection | null
  error:          string | null
}

export interface WsPayload {
  encoding: 'utf-8' | 'base64'
  content:  string
  kind:     'text' | 'binary'
  bytes:    number
  clipped:  boolean
}

export interface WsFrame {
  seq:          number
  direction:    FrameDirection
  opcode:       string
  size:         number
  wire_size:    number
  truncated:    boolean
  masked:       boolean
  compressed:   boolean
  inflated:     boolean
  fragments:    number
  close_code:   number | null
  close_reason: string | null
  observed_at:  string
  payload:      WsPayload
}

export interface WsFramePage {
  flow_id:        number
  frames:         WsFrame[]
  next_after_seq: number | null
}

export interface WsFrameQuery {
  after_seq?: number
  limit?:     number
  direction?: FrameDirection[]
  opcode?:    FrameOpcode[]
  search?:    string
}

export interface WsFramesEvent {
  flow_id:  number
  count:    number
  last_seq: number
  total:    number
}

export interface WsClosedEvent {
  flow_id:        number
  close_code:     number | null
  close_reason:   string | null
  closed_by:      FrameDirection | null
  client_frames:  number
  server_frames:  number
  dropped_frames: number
  error:          string | null
}

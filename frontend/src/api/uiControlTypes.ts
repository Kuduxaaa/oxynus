/**
 * Agent interface control over the realtime channel
 * (`docs/agents/ui-control.md`): the `ui.action` event an agent's tool
 * sends to this window, and the `ui.ack` the window answers with.
 */

export type UiActionKind = 'open' | 'highlight' | 'select' | 'navigate'

export type UiObjectKind = 'flow' | 'note' | 'finding' | 'report' | 'report_section' | 'comparison' | 'repeater_tab' | 'asset'

export interface UiObjectRef {
  kind:       UiObjectKind
  id:         number
  label:      string
  report_id?: number
}

export interface UiHighlightSpec {
  text?:       string
  occurrence?: number
  line_start?: number
  line_end?:   number
  part?:       'request' | 'response'
}

export interface UiAction {
  action_id:       string
  window:          string
  action:          UiActionKind
  conversation_id: number
  agent:           { id: string | null; name: string }
  ref?:            UiObjectRef
  highlight?:      UiHighlightSpec | null
  module?:         string
  refs?:           UiObjectRef[]
  target?:         string
}

export type UiAckStatus = 'done' | 'declined' | 'failed'

export interface UiAckDetail {
  found?:   boolean
  matched?: number
  reason?:  string
}

export interface UiAck {
  op:        'ui.ack'
  action_id: string
  status:    UiAckStatus
  detail:    UiAckDetail
}

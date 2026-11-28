/**
 * Research references in conversations: Bridge references
 * (`{kind, id}`, `docs/agents/bridge-routes.md#objects`) and the
 * `[[kind:id]]` mentions the composer writes, mapped to the note link
 * kinds so a chip opens its object in its own module.
 */

import type { BridgeRef, BridgeRefKind } from '@/api/bridgeTypes'
import type { NoteLinkKind } from '@/api/notesTypes'
import { codeRanges } from '@/utils/notes/links'

export const MAX_REFS = 50

const MENTION = /\[\[([a-z_]+):([A-Za-z0-9_-]{1,64})(?:\|([^\]\n]{1,200}))?\]\]/g

const TO_NOTE: Partial<Record<BridgeRefKind, NoteLinkKind>> = {
  flow:               'flow',
  finding:            'finding',
  target:             'target',
  note:               'note',
  scan:               'scan',
  payload_collection: 'payloads',
  attack:             'attack',
  repeater:           'repeater',
  repeater_tab:       'repeater',
  comparison:         'comparison',
  asset:              'asset',
}

const FROM_NOTE: Record<string, BridgeRefKind> = {
  payloads: 'payload_collection',
  repeater: 'repeater_tab',
}

const LABELS: Partial<Record<BridgeRefKind, string>> = {
  flow:               'Request',
  finding:            'Finding',
  target:             'Target',
  note:               'Note',
  scan:               'Scan',
  payload_collection: 'Payloads',
  attack:             'Attack',
  repeater:           'Repeater',
  repeater_tab:       'Repeater tab',
  comparison:         'Comparison',
  asset:              'Asset',
  report:             'Report',
  report_section:     'Section',
  file:               'File',
  ws_session:         'WebSocket',
  ws_frame:           'Frame',
  task:               'Task',
  vault:              'Vault',
}

const KINDS = new Set<string>([...Object.keys(LABELS), 'note_folder', 'repeater_send', 'tag', 'view', 'conversation', 'message'])

export interface AttachedRef extends BridgeRef {
  label?: string
}

/**
 * A stable key of a reference.
 */
export function refKey(ref: BridgeRef): string {
  return `${ref.kind}:${ref.id}`
}

/**
 * The note link kind of a reference, when its module opens it the way
 * a note link does.
 */
export function noteKind(ref: BridgeRef): NoteLinkKind | null {
  return TO_NOTE[ref.kind] ?? null
}

/**
 * The Bridge kind of a mention kind (`payloads` and `repeater` are the
 * note names of collections and Repeater tabs).
 */
export function bridgeKind(kind: string): BridgeRefKind | null {
  const mapped = FROM_NOTE[kind] ?? kind

  return KINDS.has(mapped) ? (mapped as BridgeRefKind) : null
}

/**
 * Human name of a reference kind.
 */
export function kindName(kind: BridgeRefKind): string {
  return LABELS[kind] ?? kind.replace(/_/g, ' ')
}

/**
 * The text of a chip: its label when known, else kind and id.
 */
export function refLabel(ref: AttachedRef): string {
  return ref.label?.trim() || `${kindName(ref.kind)} #${ref.id}`
}

/**
 * References without duplicates, at most `limit` (the Bridge keeps 50
 * per message).
 */
export function dedupeRefs<T extends BridgeRef>(refs: T[], limit = MAX_REFS): T[] {
  const seen = new Set<string>()
  const result: T[] = []

  for (const ref of refs) {
    const key = refKey(ref)

    if (!seen.has(key) && result.length < limit) {
      seen.add(key)
      result.push(ref)
    }
  }

  return result
}

/**
 * The `[[kind:id]]` mentions in a text, outside code, as references.
 */
export function mentionedRefs(text: string): AttachedRef[] {
  const code = codeRanges(text)
  const refs: AttachedRef[] = []

  for (const match of text.matchAll(MENTION)) {
    const start = match.index ?? 0
    const kind = bridgeKind(match[1]!)

    if (!kind || code.some(([from, to]) => start >= from && start < to)) {
      continue
    }

    const id = /^\d+$/.test(match[2]!) ? Number(match[2]) : match[2]!

    refs.push({ kind, id, ...(match[3] ? { label: match[3] } : {}) })
  }

  return refs
}

/**
 * What a message sends as references: the attached chips, then the
 * mentions in its text, bare (labels stay in the interface).
 */
export function messageRefs(attached: AttachedRef[], text: string): BridgeRef[] {
  return dedupeRefs([...attached, ...mentionedRefs(text)]).map(({ kind, id, revision_id }) => (revision_id ? { kind, id, revision_id } : { kind, id }))
}

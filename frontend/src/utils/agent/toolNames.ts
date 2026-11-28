/**
 * Tool names in plain words for the conversation: `vault_get` → "Read
 * vault", `note_list` → "List notes", an icon by what the tool does, and
 * a short target from its arguments ("request #812").
 */

import type { IconName } from '@/components/icons/icon-paths'

const VERBS: Record<string, string> = {
  get:     'Read',
  read:    'Read',
  show:    'Read',
  list:    'List',
  search:  'Search',
  find:    'Search',
  query:   'Search',
  create:  'Create',
  add:     'Add',
  update:  'Update',
  set:     'Set',
  delete:  'Delete',
  remove:  'Remove',
  send:    'Send',
  run:     'Run',
  start:   'Start',
  stop:    'Stop',
  export:  'Export',
  import:  'Import',
}

const NOUNS: Record<string, string> = {
  flow:    'request',
  flows:   'requests',
  vault:   'vault',
  note:    'note',
  asset:   'asset',
  finding: 'finding',
  report:  'report',
  scan:    'scan',
}

const ICONS: Record<string, IconName> = {
  Read:   'eye',
  List:   'layers',
  Search: 'search',
  Create: 'plus',
  Add:    'plus',
  Update: 'refresh',
  Set:    'refresh',
  Delete: 'trash',
  Remove: 'trash',
  Send:   'send',
  Run:    'play',
  Start:  'play',
  Stop:   'stop',
  Export: 'download',
  Import: 'upload',
}

const TARGET_KEYS = ['query', 'q', 'name', 'title', 'url', 'path', 'host', 'pattern']

function plural(noun: string): string {
  return noun.endsWith('s') ? noun : `${noun}s`
}

/**
 * A tool name in words: `vault_get` → "Read vault", `note_list` → "List
 * notes"; an unknown shape is spaced out ("bridge reply").
 */
export function toolLabel(name: string): string {
  const parts = name.split(/[_.]/).filter(Boolean)
  const index = parts.findIndex((part) => part in VERBS)

  if (index < 0) {
    return parts.join(' ') || name
  }

  const verb = VERBS[parts[index]!]!
  const nouns = parts.filter((_, at) => at !== index).map((part) => NOUNS[part] ?? part)
  const noun = nouns.join(' ')

  if (!noun) {
    return verb
  }

  return verb === 'List' || verb === 'Search' ? `${verb} ${plural(noun)}` : `${verb} ${noun}`
}

/**
 * The icon of a tool by what it does.
 */
export function toolIcon(name: string): IconName {
  return ICONS[toolLabel(name).split(' ')[0]!] ?? 'cpu'
}

/**
 * A short target from a call's arguments: the first `<kind>_id`
 * ("request #812"), else a query, name or URL, shortened.
 */
export function toolTarget(args: Record<string, unknown> | null, limit = 48): string {
  if (!args) {
    return ''
  }

  for (const [key, value] of Object.entries(args)) {
    const match = /^(.+)_id$/.exec(key)

    if (match && (typeof value === 'number' || typeof value === 'string')) {
      return `${NOUNS[match[1]!] ?? match[1]!.replace(/_/g, ' ')} #${value}`
    }
  }

  for (const key of TARGET_KEYS) {
    const value = args[key]

    if (typeof value === 'string' && value.trim()) {
      const text = value.trim()

      return text.length > limit ? `${text.slice(0, limit - 1)}…` : text
    }
  }

  return ''
}


/**
 * Intercept store: the interception switch and options, the queue of held
 * requests and responses, and the decision on each one.
 *
 * The backend holds the real messages; this store mirrors its queue over
 * the realtime channel (held, released, updated) and keeps the user's
 * unsent edits per item, so moving between held items never loses them.
 * Forwarding sends only what actually changed; an untouched item is
 * forwarded as captured.
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { realtime } from '@/api/realtime'
import { interceptApi } from '@/api/resources'
import type {
  InterceptEdit,
  InterceptItemDetail,
  InterceptItemSummary,
  InterceptOptions,
  InterceptReleased,
  InterceptState,
} from '@/api/types'
import { parseRawRequest, parseRawResponse, wireVersion } from '@/utils/httpMessage'

type OptionPatch = Partial<Pick<InterceptOptions, 'enabled' | 'requests' | 'responses' | 'in_scope_only'>>

/**
 * Raw editable text of a held message: start line, headers and, when the
 * body can be edited and is text, the body.
 */
export function itemRaw(item: InterceptItemDetail): string {
  const head =
    item.direction === 'request'
      ? `${item.method} ${item.url} ${wireVersion(item.http_version)}`
      : `${wireVersion(item.http_version)} ${item.status_code ?? ''} ${item.reason ?? ''}`.trimEnd()

  const headers = item.headers.map(([name, value]) => `${name}: ${value}`).join('\n')
  const body = item.raw_body?.encoding === 'utf-8' ? item.raw_body.content : ''

  return `${head}${headers ? `\n${headers}` : ''}\n\n${body}`
}

/**
 * Whether the body is shown in the editor; binary and oversized bodies
 * are forwarded untouched.
 */
export function bodyInEditor(item: InterceptItemDetail): boolean {
  return item.body_editable && (!item.raw_body || item.raw_body.encoding === 'utf-8')
}

function sameHeaders(a: [string, string][], b: [string, string][]): boolean {
  return a.length === b.length && a.every(([name, value], index) => name === b[index]?.[0] && value === b[index]?.[1])
}

/**
 * Turn edited raw text into the minimal edit for the backend.
 */
export function buildEdit(item: InterceptItemDetail, raw: string): { edit: InterceptEdit | null; error: string | null } {
  const original = item.raw_body?.encoding === 'utf-8' ? item.raw_body.content : ''
  const edit: InterceptEdit = {}

  if (item.direction === 'request') {
    const { value, error } = parseRawRequest(raw)

    if (!value) {
      return { edit: null, error: error ?? 'Write the request line first' }
    }

    if (value.method !== item.method) edit.method = value.method
    if (value.target !== item.url) edit.url = value.target
    if (!sameHeaders(value.headers, item.headers)) edit.headers = value.headers
    if (bodyInEditor(item) && value.body !== original) edit.body = value.body
  } else {
    const { value, error } = parseRawResponse(raw)

    if (!value) {
      return { edit: null, error: error ?? 'Write the status line first' }
    }

    if (value.status !== item.status_code) edit.status_code = value.status
    if (value.reason !== (item.reason ?? '')) edit.reason = value.reason
    if (!sameHeaders(value.headers, item.headers)) edit.headers = value.headers
    if (bodyInEditor(item) && value.body !== original) edit.body = value.body
  }

  if (edit.body !== undefined) {
    edit.body_encoding = 'utf-8'
  }

  return { edit: Object.keys(edit).length ? edit : null, error: null }
}

export const useInterceptStore = defineStore('intercept', () => {
  const options = ref<InterceptOptions | null>(null)
  const held = ref<InterceptItemSummary[]>([])
  const selectedId = ref<number | null>(null)
  const detail = ref<InterceptItemDetail | null>(null)
  const drafts = ref<Record<number, string>>({})
  const busy = ref<Set<number>>(new Set())
  const loadError = ref<string | null>(null)

  const enabled = computed<boolean>(() => Boolean(options.value?.enabled))
  const selected = computed<InterceptItemSummary | undefined>(() => held.value.find((item) => item.id === selectedId.value))

  function apply(state: InterceptState): void {
    const { held: items, ...rest } = state

    options.value = rest
    held.value = [...items].sort((a, b) => a.id - b.id)

    if (selectedId.value === null || !held.value.some((item) => item.id === selectedId.value)) {
      void select(held.value[0]?.id ?? null)
    }
  }

  async function load(): Promise<void> {
    try {
      apply(await interceptApi.state())
      loadError.value = null
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : 'Could not load intercept state'
    }
  }

  async function setOptions(patch: OptionPatch): Promise<void> {
    apply(await interceptApi.update(patch))
  }

  async function select(id: number | null): Promise<void> {
    selectedId.value = id

    if (id === null) {
      detail.value = null

      return
    }

    try {
      const item = await interceptApi.item(id)

      if (selectedId.value === id) {
        detail.value = item
      }
    } catch {
      remove(id)
    }
  }

  function draftOf(item: InterceptItemDetail): string {
    return drafts.value[item.id] ?? itemRaw(item)
  }

  function setDraft(id: number, raw: string): void {
    drafts.value = { ...drafts.value, [id]: raw }
  }

  function remove(id: number): void {
    const index = held.value.findIndex((item) => item.id === id)

    held.value = held.value.filter((item) => item.id !== id)

    const { [id]: _dropped, ...rest } = drafts.value

    drafts.value = rest

    if (selectedId.value === id) {
      const next = held.value[Math.min(Math.max(index, 0), held.value.length - 1)]

      void select(next?.id ?? null)
    }
  }

  async function decide(id: number, action: () => Promise<unknown>): Promise<void> {
    busy.value = new Set(busy.value).add(id)

    try {
      await action()
      remove(id)
    } finally {
      const next = new Set(busy.value)

      next.delete(id)
      busy.value = next
    }
  }

  /**
   * Forward a held item, sending only the parts the user changed.
   */
  async function forward(item: InterceptItemDetail, raw?: string): Promise<boolean> {
    const text = raw ?? drafts.value[item.id]
    const { edit, error } = text === undefined ? { edit: null, error: null } : buildEdit(item, text)

    if (error) {
      throw new Error(error)
    }

    await decide(item.id, () => interceptApi.forward(item.id, edit ?? undefined))

    return edit !== null
  }

  async function drop(id: number): Promise<void> {
    await decide(id, () => interceptApi.drop(id))
  }

  async function releaseAll(): Promise<number> {
    const { released } = await interceptApi.release()

    await load()

    return released
  }

  realtime.on('intercept.held', (message) => {
    const item = message.data as InterceptItemSummary

    if (!held.value.some((existing) => existing.id === item.id)) {
      held.value = [...held.value, item].sort((a, b) => a.id - b.id)
    }

    if (selectedId.value === null) {
      void select(item.id)
    }
  })

  realtime.on('intercept.released', (message) => {
    remove((message.data as InterceptReleased).id)
  })

  realtime.on('intercept.updated', (message) => {
    options.value = message.data as InterceptOptions
  })

  realtime.on('reconnected', () => void load())

  return {
    options,
    held,
    selectedId,
    selected,
    detail,
    drafts,
    busy,
    loadError,
    enabled,
    load,
    setOptions,
    select,
    draftOf,
    setDraft,
    forward,
    drop,
    releaseAll,
  }
})

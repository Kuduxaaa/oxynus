/**
 * Checking the `[[kind:id]]` references an agent's or a model's reply
 * cites against its vault (`docs/agents/ai-evaluation.md`).
 *
 * Replies are checked once they are complete: requests made in the same
 * moment are sent together (one backend call per vault), and each
 * message's result is kept, so scrolling a thread does not ask again.
 * `summary` turns the result into what the reply's evidence line says.
 */

import { referencesApi } from '@/api/resources'
import type { NoteLink } from '@/api/notesTypes'

interface Pending {
  key:     string
  text:    string
  resolve: (links: NoteLink[]) => void
  reject:  (error: unknown) => void
}

const REFERENCE = /\[\[[a-z_]+:\d+(?:\|[^\]\n]*)?\]\]/

const results = new Map<string, NoteLink[]>()
const waiting = new Map<number, Pending[]>()

export interface EvidenceSummary {
  found:   number
  missing: number
  cited:   boolean
}

/**
 * Whether a text cites any reference at all.
 */
export function cites(text: string): boolean {
  return REFERENCE.test(text)
}

async function flush(vaultId: number): Promise<void> {
  const batch = waiting.get(vaultId) ?? []

  waiting.delete(vaultId)

  try {
    const { results: found } = await referencesApi.resolve(vaultId, batch.map((item) => item.text))

    batch.forEach((item, index) => {
      const links = found[index] ?? []

      results.set(item.key, links)
      item.resolve(links)
    })
  } catch (error) {
    batch.forEach((item) => item.reject(error))
  }
}

/**
 * The references of one complete reply, checked in its vault.
 */
export function checkEvidence(vaultId: number, messageId: number, text: string): Promise<NoteLink[]> {
  const key = `${vaultId}:${messageId}:${text.length}`
  const known = results.get(key)

  if (known) {
    return Promise.resolve(known)
  }

  return new Promise((resolve, reject) => {
    const queue = waiting.get(vaultId)

    if (queue) {
      queue.push({ key, text, resolve, reject })

      return
    }

    waiting.set(vaultId, [{ key, text, resolve, reject }])
    window.setTimeout(() => void flush(vaultId), 30)
  })
}

/**
 * What a reply's evidence line says.
 */
export function summary(links: NoteLink[]): EvidenceSummary {
  const found = links.filter((link) => link.exists).length

  return { found, missing: links.length - found, cited: links.length > 0 }
}

/**
 * Bug bounty accounts and the program directory
 * (`docs/guides/programs.md`). The directory is read a page at a time.
 * Pages are kept in memory for this session, keyed by their query: a page
 * seen before shows at once and is read again in the background when it
 * is older than `FRESH_MS`. Syncing, watching or making a vault clears
 * them. Nothing is cached across reloads; the backend holds the accounts
 * (tokens never come back) and programs.
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { bountyApi } from '@/api/resources'
import type { AccountInput, BountyAccount, BountyProgram, DirectoryQuery, ProgramPage } from '@/api/bountyTypes'

const FRESH_MS = 60_000

const MAX_PAGES = 40

interface CachedPage {
  at:   number
  page: ProgramPage
}

/**
 * The message of a failed load, shown in place of the list.
 */
function reason(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export const useBountyStore = defineStore('bounty', () => {
  const accounts = ref<BountyAccount[]>([])
  const programs = ref<BountyProgram[]>([])
  const total = ref<number>(0)
  const loading = ref<boolean>(false)
  const error = ref<string | null>(null)
  const refreshing = ref<boolean>(false)
  const version = ref<number>(0)
  const busy = ref<Set<string>>(new Set())
  const pages = new Map<string, CachedPage>()

  let current = ''

  const connected = computed<boolean>(() => accounts.value.length > 0)

  async function loadAccounts(): Promise<void> {
    accounts.value = await bountyApi.accounts()
  }

  /**
   * Show one directory page: from memory at once when it was read before,
   * then from the backend when it is missing or no longer fresh.
   */
  async function loadDirectory(query: DirectoryQuery, force = false): Promise<void> {
    const key = JSON.stringify(query)
    const hit = pages.get(key)

    current = key

    if (hit) {
      programs.value = hit.page.items
      total.value = hit.page.total

      if (!force && Date.now() - hit.at < FRESH_MS) return
    }

    loading.value = !hit
    refreshing.value = Boolean(hit)

    try {
      const page = await bountyApi.directory(query)

      pages.set(key, { at: Date.now(), page })

      if (pages.size > MAX_PAGES) pages.delete(pages.keys().next().value as string)

      if (current === key) {
        programs.value = page.items
        total.value = page.total
        error.value = null
      }
    } catch (failure) {
      if (current === key) {
        error.value = reason(failure)
      }

      throw failure
    } finally {
      if (current === key) {
        loading.value = false
        refreshing.value = false
      }
    }
  }

  /**
   * Forget every remembered page, after something changed the directory.
   */
  function invalidate(): void {
    pages.clear()
    version.value += 1
  }

  async function load(query: DirectoryQuery): Promise<void> {
    await Promise.all([loadAccounts(), loadDirectory(query)])
  }

  async function withBusy<T>(key: string, action: () => Promise<T>): Promise<T> {
    busy.value = new Set([...busy.value, key])

    try {
      return await action()
    } finally {
      const next = new Set(busy.value)

      next.delete(key)
      busy.value = next
    }
  }

  function upsertAccount(account: BountyAccount): void {
    accounts.value = accounts.value.some((item) => item.id === account.id)
      ? accounts.value.map((item) => (item.id === account.id ? account : item))
      : [...accounts.value, account]
  }

  function upsertProgram(program: BountyProgram): void {
    programs.value = programs.value.map((item) => (item.id === program.id ? program : item))

    for (const entry of pages.values()) {
      entry.page = { ...entry.page, items: entry.page.items.map((item) => (item.id === program.id ? program : item)) }
    }
  }

  async function connect(input: AccountInput): Promise<BountyAccount> {
    const account = await bountyApi.connect(input)

    upsertAccount(account)

    return account
  }

  async function check(id: number): Promise<BountyAccount> {
    const account = await withBusy(`account:${id}`, () => bountyApi.check(id))

    upsertAccount(account)

    return account
  }

  async function sync(id: number, query: DirectoryQuery): Promise<{ added: number; updated: number; unlisted: number }> {
    const result = await withBusy(`account:${id}`, () => bountyApi.sync(id))

    upsertAccount(result.account)
    invalidate()
    await loadDirectory(query, true)

    return result
  }

  async function replaceToken(id: number, token: string): Promise<void> {
    upsertAccount(await bountyApi.updateAccount(id, { token }))
  }

  async function disconnect(id: number, query: DirectoryQuery): Promise<void> {
    await bountyApi.disconnect(id)

    accounts.value = accounts.value.filter((item) => item.id !== id)
    invalidate()
    await loadDirectory(query, true)
  }

  async function watch(program: BountyProgram, watched: boolean): Promise<void> {
    upsertProgram(await bountyApi.updateProgram(program.id, { watched }))
    invalidate()
  }

  return {
    error,
    accounts, programs, total, loading, refreshing, version, busy, connected,
    load, loadAccounts, loadDirectory, invalidate, connect, check, sync, replaceToken, disconnect, watch, upsertProgram,
  }
})

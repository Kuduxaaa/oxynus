/**
 * Bug bounty accounts and the program directory
 * (`docs/guides/programs.md`). Nothing here is cached across reloads;
 * the backend holds the accounts (tokens never come back) and programs.
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { bountyApi } from '@/api/resources'
import type { AccountInput, BountyAccount, BountyProgram, ProgramQuery } from '@/api/bountyTypes'

export const useBountyStore = defineStore('bounty', () => {
  const accounts = ref<BountyAccount[]>([])
  const programs = ref<BountyProgram[]>([])
  const loading = ref<boolean>(false)
  const busy = ref<Set<string>>(new Set())

  const connected = computed<boolean>(() => accounts.value.length > 0)

  async function load(query: ProgramQuery = {}): Promise<void> {
    loading.value = true

    try {
      const [rows, found] = await Promise.all([bountyApi.accounts(), bountyApi.programs(query)])

      accounts.value = rows
      programs.value = found
    } finally {
      loading.value = false
    }
  }

  async function loadPrograms(query: ProgramQuery = {}): Promise<void> {
    programs.value = await bountyApi.programs(query)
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

  async function sync(id: number, query: ProgramQuery = {}): Promise<{ added: number; updated: number; unlisted: number }> {
    const result = await withBusy(`account:${id}`, () => bountyApi.sync(id))

    upsertAccount(result.account)
    await loadPrograms(query)

    return result
  }

  async function replaceToken(id: number, token: string): Promise<void> {
    upsertAccount(await bountyApi.updateAccount(id, { token }))
  }

  async function disconnect(id: number, query: ProgramQuery = {}): Promise<void> {
    await bountyApi.disconnect(id)

    accounts.value = accounts.value.filter((item) => item.id !== id)
    await loadPrograms(query)
  }

  async function watch(program: BountyProgram, watched: boolean): Promise<void> {
    upsertProgram(await bountyApi.updateProgram(program.id, { watched }))
  }

  return { accounts, programs, loading, busy, connected, load, loadPrograms, connect, check, sync, replaceToken, disconnect, watch, upsertProgram }
})

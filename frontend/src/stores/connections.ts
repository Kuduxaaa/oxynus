/**
 * Connections: the status, permission model, tokens and agents shown in
 * Settings → Connections. The backend is the source of truth; lists are
 * refreshed on the `agent.token.*` and `agent.updated` events.
 *
 * Create and rotate return the issued token to the caller, which shows
 * the plaintext once and drops it. The store never holds a plaintext and
 * nothing here is persisted.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { connectionsApi } from '@/api/resources'
import { realtime } from '@/api/realtime'
import { t } from '@/i18n'
import type {
  AgentRead, ConnectionsStatus, PermissionModel, TokenCreate, TokenIssued, TokenRead, TokenUpdate,
} from '@/api/connectionsTypes'
import { useUiStore } from './ui'

export const useConnectionsStore = defineStore('connections', () => {
  const status = ref<ConnectionsStatus | null>(null)
  const model = ref<PermissionModel | null>(null)
  const tokens = ref<TokenRead[]>([])
  const agents = ref<AgentRead[]>([])
  const loaded = ref<boolean>(false)
  const loading = ref<boolean>(false)
  const error = ref<string | null>(null)

  const ui = useUiStore()

  /**
   * Load everything the Connections pages show.
   */
  async function load(): Promise<void> {
    loading.value = true

    try {
      const [nextStatus, nextModel, nextTokens, nextAgents] = await Promise.all([
        connectionsApi.status(),
        connectionsApi.permissions(),
        connectionsApi.tokens(),
        connectionsApi.agents(),
      ])

      status.value = nextStatus
      model.value = nextModel
      tokens.value = nextTokens
      agents.value = nextAgents
      error.value = null
      loaded.value = true
    } catch (failure) {
      error.value = failure instanceof Error ? failure.message : t('connections.store.loadFailed')
    } finally {
      loading.value = false
    }
  }

  /**
   * Re-read the lists after a change, quietly.
   */
  async function refresh(): Promise<void> {
    if (!loaded.value) {
      return
    }

    try {
      const [nextStatus, nextTokens, nextAgents] = await Promise.all([connectionsApi.status(), connectionsApi.tokens(), connectionsApi.agents()])

      status.value = nextStatus
      tokens.value = nextTokens
      agents.value = nextAgents
    } catch {
      return
    }
  }

  /**
   * Issue a token; the caller shows the plaintext once.
   */
  async function create(input: TokenCreate): Promise<TokenIssued> {
    const issued = await connectionsApi.createToken(input)

    await refresh()

    return issued
  }

  /**
   * Change a token.
   */
  async function update(id: number, input: TokenUpdate): Promise<TokenRead> {
    const token = await connectionsApi.updateToken(id, input)

    await refresh()
    ui.notify(t('connections.store.saved', { name: token.name }))

    return token
  }

  /**
   * Rotate a token; the caller shows the new plaintext once.
   */
  async function rotate(id: number): Promise<TokenIssued> {
    const issued = await connectionsApi.rotateToken(id)

    await refresh()

    return issued
  }

  /**
   * Revoke a token now.
   */
  async function revoke(id: number): Promise<void> {
    const token = await connectionsApi.revokeToken(id)

    await refresh()
    ui.notify(t('connections.store.revoked', { name: token.name }), 'neutral')
  }

  /**
   * Rename an agent.
   */
  async function rename(id: string, displayName: string): Promise<void> {
    await connectionsApi.renameAgent(id, displayName)
    await refresh()
  }

  /**
   * Disconnect an agent (closes its streams; does not revoke).
   */
  async function disconnect(id: string): Promise<void> {
    const agent = await connectionsApi.disconnectAgent(id)

    await refresh()
    ui.notify(t('connections.store.disconnected', { name: agent.display_name }), 'neutral')
  }

  for (const event of ['agent.token.updated', 'agent.token.revoked', 'agent.updated']) {
    realtime.on(event, () => {
      void refresh()
    })
  }

  return { status, model, tokens, agents, loaded, loading, error, load, refresh, create, update, rotate, revoke, rename, disconnect }
})

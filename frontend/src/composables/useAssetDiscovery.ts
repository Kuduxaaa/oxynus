/**
 * The Assets › Discover actions (`docs/guides/assets.md`): each asks the
 * backend for one active or passive discovery step on the active vault,
 * reloads the list and says what it found. `discovering` is true while
 * any of them runs, so the menu waits.
 */

import { computed, ref, type ComputedRef } from 'vue'
import { assetsApi } from '@/api/resources'
import { useAssetsStore } from '@/stores/assets'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

export interface AssetDiscovery {
  discovering:         ComputedRef<boolean>
  resolveNames:        () => Promise<void>
  collectCertificates: () => Promise<void>
  findWebSockets:      () => Promise<void>
  probeServices:       () => Promise<void>
  scanPorts:           () => Promise<void>
  findSubdomains:      () => Promise<void>
  analyzeScripts:      () => Promise<void>
}

export function useAssetDiscovery(): AssetDiscovery {
  const assets = useAssetsStore()
  const vaults = useVaultsStore()
  const ui = useUiStore()

  const resolving = ref<boolean>(false)
  const reading = ref<boolean>(false)
  const finding = ref<boolean>(false)
  const scanningPorts = ref<boolean>(false)
  const probing = ref<boolean>(false)
  const collecting = ref<boolean>(false)
  const handshaking = ref<boolean>(false)
  const discovering = computed<boolean>(() => reading.value || resolving.value || finding.value || scanningPorts.value || probing.value || collecting.value || handshaking.value)

  async function attempt(action: () => Promise<unknown>): Promise<void> {
    try {
      await action()
    } catch (error) {
      ui.fail(error)
    }
  }

  /**
   * Resolve the vault's in-scope names and import their addresses.
   */
  function resolveNames(): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null) {
      return Promise.resolve()
    }

    resolving.value = true

    return attempt(async () => {
      const result = await assetsApi.resolve(vaultId)

      await assets.load()

      if (!result.resolved.length && !result.failed.length) {
        ui.notify('No in-scope domain or subdomain to resolve')
      } else {
        ui.notify(`Resolved ${result.resolved.length} of ${result.resolved.length + result.failed.length} names · ${result.imported?.assets ?? 0} assets from the answers`)
      }
    }).finally(() => (resolving.value = false))
  }

  /**
   * Read the TLS certificates of the in-scope HTTPS services.
   */
  function collectCertificates(): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null) {
      return Promise.resolve()
    }

    collecting.value = true

    return attempt(async () => {
      const result = await assetsApi.certificates(vaultId)
      const names = new Set(result.certificates.flatMap((item) => item.names))

      await assets.load()
      ui.notify(result.certificates.length || result.skipped.length
        ? `${result.certificates.length} ${result.certificates.length === 1 ? 'certificate' : 'certificates'} naming ${names.size} hosts · ${result.created} new assets${result.skipped.length ? ` · ${result.skipped.length} skipped` : ''}`
        : 'No in-scope host or HTTPS service in the inventory')
    }).finally(() => (collecting.value = false))
  }

  /**
   * Try a WebSocket upgrade on common paths of the in-scope web services.
   */
  function findWebSockets(): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null) {
      return Promise.resolve()
    }

    handshaking.value = true

    return attempt(async () => {
      const result = await assetsApi.websockets(vaultId)

      await assets.load()
      ui.notify(result.tried || result.skipped.length
        ? `${result.found.length} ${result.found.length === 1 ? 'WebSocket' : 'WebSockets'} from ${result.tried} handshakes · ${result.created} new assets${result.skipped.length ? ` · ${result.skipped.length} skipped` : ''}`
        : 'No in-scope host or web service in the inventory')
    }).finally(() => (handshaking.value = false))
  }

  /**
   * Ask each in-scope web service for its front page, then sync.
   */
  function probeServices(): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null) {
      return Promise.resolve()
    }

    probing.value = true

    return attempt(async () => {
      const result = await assetsApi.probe(vaultId)

      await assets.load()
      ui.notify(result.answered.length || result.failed.length
        ? `${result.answered.length} answered · ${result.failed.length} did not · ${result.synced.created} new assets from the answers`
        : 'No in-scope host or web service in the inventory to probe')
    }).finally(() => (probing.value = false))
  }

  /**
   * Connect-scan common ports of the vault's in-scope hosts.
   */
  function scanPorts(): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null) {
      return Promise.resolve()
    }

    scanningPorts.value = true

    return attempt(async () => {
      const result = await assetsApi.ports(vaultId)

      await assets.load()

      const skipped = result.skipped.length ? ` · skipped ${result.skipped.map((item) => `${item.host} (${item.reason})`).join(', ')}` : ''

      ui.notify(result.scanned.length || result.skipped.length
        ? `${result.open} open ${result.open === 1 ? 'port' : 'ports'} on ${result.scanned.length} ${result.scanned.length === 1 ? 'host' : 'hosts'}${skipped}`
        : 'No in-scope host in the inventory to scan')
    }).finally(() => (scanningPorts.value = false))
  }

  /**
   * Try common names under the vault's in-scope domains.
   */
  function findSubdomains(): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null) {
      return Promise.resolve()
    }

    finding.value = true

    return attempt(async () => {
      const result = await assetsApi.subdomains(vaultId)

      await assets.load()

      if (!result.domains.length) {
        ui.notify('No in-scope domain in the inventory to search under')
      } else {
        const wild = result.wildcard.length ? ` · skipped ${result.wildcard.join(', ')} (wildcard DNS)` : ''

        ui.notify(`Found ${result.found.length} of ${result.tried} names under ${result.domains.length} ${result.domains.length === 1 ? 'domain' : 'domains'}${wild}`)
      }
    }).finally(() => (finding.value = false))
  }

  /**
   * Read captured scripts for the endpoints they name.
   */
  function analyzeScripts(): Promise<void> {
    const vaultId = vaults.activeId

    if (vaultId === null) {
      return Promise.resolve()
    }

    reading.value = true

    return attempt(async () => {
      const result = await assetsApi.scripts(vaultId)

      await assets.load()
      ui.notify(result.scripts
        ? `Read ${result.scripts} ${result.scripts === 1 ? 'script' : 'scripts'} · ${result.endpoints} endpoints named · ${result.created} new`
        : 'No JavaScript in history yet; browse the site through the proxy first')
    }).finally(() => (reading.value = false))
  }

  return { discovering, resolveNames, collectCertificates, findWebSockets, probeServices, scanPorts, findSubdomains, analyzeScripts }
}

<script setup lang="ts">
/**
 * Assets: the vault's inventory of domains, hosts, services, endpoints,
 * parameters, APIs and technologies, built from recorded research (the
 * proxy, scans, findings, targets, imports) and reviewed by the user.
 * Type, review and scope filters with counts in the sidebar; search,
 * sort and Sync (read research recorded since the last sync) in the
 * header; Ctrl/Shift selection for bulk review; the inspector on the
 * right. The Graph view draws the same filtered assets with their
 * relations (`PAssetGraph`). Discovery never grants testing permission: scope stays where
 * the vault's scope puts it.
 */

import PTableStatus from '@/components/table/PTableStatus.vue'
import { computed, ref, watch } from 'vue'
import { watchDebounced } from '@vueuse/core'
import { useRouter } from 'vue-router'
import PButton from '@/components/atoms/PButton.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PAssetProviders from '@/components/assets/PAssetProviders.vue'
import PAssetRecheck from '@/components/assets/PAssetRecheck.vue'
import PAssetGraph from '@/components/assets/PAssetGraph.vue'
import PAssetImport from '@/components/assets/PAssetImport.vue'
import PAssetInspector from '@/components/assets/PAssetInspector.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useAssetTransfer } from '@/composables/useAssetTransfer'
import PAssetTable from '@/components/assets/PAssetTable.vue'
import PFilterGroup from '@/components/molecules/PFilterGroup.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import type { AssetQuery, AssetReview, AssetScope, AssetSort, AssetSummary, AssetType, GraphViewState } from '@/api/assetTypes'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { useAssetsStore } from '@/stores/assets'
import { useUiStore } from '@/stores/ui'
import { assetsApi } from '@/api/resources'
import { useVaultsStore } from '@/stores/vaults'
import { clicked, emptySelection, type SelectionState } from '@/utils/findingSelection'
import type { AssetAction } from '@/utils/menus/asset'

const TYPES = ['all', 'domain', 'subdomain', 'ip', 'service', 'endpoint', 'parameter', 'api', 'technology', 'certificate', 'websocket', 'email', 'repository', 'cloud_resource'] as const
const REVIEWS = ['all', 'discovered', 'accepted', 'ignored'] as const
const SCOPES = ['all', 'in', 'out', 'unknown'] as const
const SORTS: { value: AssetSort; label: string }[] = [
  { value: 'last_seen', label: 'Last seen' },
  { value: 'first_seen', label: 'First seen' },
  { value: 'value', label: 'Value' },
  { value: 'confidence', label: 'Confidence' },
  { value: 'observations', label: 'Most observed' },
]

const assets = useAssetsStore()
const vaults = useVaultsStore()
const ui = useUiStore()
const menu = useObjectMenu()
const router = useRouter()

const type = ref<string>('all')
const review = ref<string>('discovered')
const scope = ref<string>('all')
const sort = ref<AssetSort>('last_seen')
const search = ref<string>('')
const typed = ref<string>('')
const picked = ref<SelectionState>(emptySelection())
const syncing = ref<boolean>(false)
const resolving = ref<boolean>(false)
const reading = ref<boolean>(false)
const finding = ref<boolean>(false)
const scanningPorts = ref<boolean>(false)
const probing = ref<boolean>(false)
const collecting = ref<boolean>(false)
const discovering = computed<boolean>(() => reading.value || resolving.value || finding.value || scanningPorts.value || probing.value || collecting.value)
const mode = ref<'list' | 'graph'>('list')
const importing = ref<boolean>(false)
const looking = ref<boolean>(false)
const rechecking = ref<boolean>(false)

const transfer = useAssetTransfer(() => query.value)

const MODES: { value: 'list' | 'graph'; label: string }[] = [{ value: 'list', label: 'List' }, { value: 'graph', label: 'Graph' }]

const graphFilters = computed(() => {
  const { sort: _sort, ...filters } = query.value

  return filters
})

watchDebounced(search, (value) => (typed.value = value), { debounce: 250 })

const query = computed<AssetQuery>(() => ({
  type:   type.value === 'all' ? undefined : [type.value as AssetType],
  review: review.value === 'all' ? undefined : [review.value as AssetReview],
  scope:  scope.value === 'all' ? undefined : [scope.value as AssetScope],
  search: typed.value.trim() || undefined,
  sort:   sort.value,
}))

watch([query, () => vaults.activeId], () => {
  picked.value = emptySelection()
  assets.setQuery(query.value)
}, { immediate: true })

const typeCounts = computed(() => assets.counts?.by_type ?? {})
const reviewCounts = computed(() => assets.counts?.by_review ?? {})
const scopeCounts = computed(() => assets.counts?.by_scope ?? {})

/**
 * Take the page filters of a saved graph view.
 */
function applyView(state: GraphViewState): void {
  type.value = state.type?.[0] ?? 'all'
  review.value = state.review?.[0] ?? 'all'
  scope.value = state.scope?.[0] ?? 'all'
  search.value = state.search ?? ''
  typed.value = search.value
}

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

function sync(): Promise<void> {
  syncing.value = true

  return attempt(async () => {
    const created = await assets.sync()

    ui.notify(created ? `${created} new ${created === 1 ? 'asset' : 'assets'} from recorded research` : 'Inventory is up to date')
  }).finally(() => (syncing.value = false))
}

function bulk(decision: AssetReview): Promise<void> {
  const ids = [...picked.value.ids]

  return attempt(async () => {
    const updated = await assets.review(ids, decision)

    ui.notify(`${updated} ${updated === 1 ? 'asset' : 'assets'} marked ${decision}`)
    picked.value = emptySelection()
  })
}

function targets(asset: AssetSummary): number[] {
  return picked.value.ids.has(asset.id) ? [...picked.value.ids] : [asset.id]
}

function run(asset: AssetSummary, action: AssetAction): void {
  switch (action) {
    case 'open':    void attempt(() => assets.open(asset.id)); break
    case 'accept':  void attempt(() => assets.review(targets(asset), 'accepted')); break
    case 'ignore':  void attempt(() => assets.review(targets(asset), 'ignored')); break
    case 'reset':   void attempt(() => assets.review(targets(asset), 'discovered')); break
    case 'history': void router.push({ path: '/proxy', query: { tool: 'history', host: asset.host ?? undefined } }); break
    case 'copy':    void menu.copy(asset.value, 'Value copied'); break
    case 'delete':  void attempt(() => assets.remove(asset.id)); break
  }
}
</script>

<template>
  <PSecondaryNav title="Inventory" :footer="`${assets.items.length} of ${assets.total} assets`">
    <PFilterGroup v-model="review" label="Review" :options="REVIEWS" :counts="reviewCounts" />
    <PFilterGroup v-model="scope" label="Scope" :options="SCOPES" :counts="scopeCounts" />
    <PFilterGroup v-model="type" label="Type" :options="TYPES" :counts="typeCounts" />
  </PSecondaryNav>

  <PMainPanel>
    <div class="p-assets" :class="{ 'has-inspector': assets.detail }">
      <section class="p-assets__main">
        <header class="p-assets__head">
          <div>
            <h1>Assets</h1>
            <p>What recorded research has seen in this vault. Review new discoveries; scope is set on the vault, not here.</p>
          </div>
          <div class="p-assets__actions">
            <PSegmented v-model="mode" :options="MODES" label="Show assets as" />
            <PButton variant="ghost" size="sm" :disabled="!vaults.active" @click="importing = !importing">Import…</PButton>
            <PButton variant="ghost" size="sm" :disabled="!vaults.active" @click="looking = !looking">Passive lookup…</PButton>
            <DropdownMenu @update:open="(open: boolean) => open && transfer.loadPolicy()">
              <DropdownMenuTrigger as-child>
                <PButton variant="ghost" size="sm" :disabled="transfer.busy.value || !vaults.active">Export</PButton>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" class="w-56">
                <DropdownMenuItem @select="transfer.exportAs('json', false)">JSON, secrets masked</DropdownMenuItem>
                <DropdownMenuItem @select="transfer.exportAs('csv', false)">CSV, secrets masked</DropdownMenuItem>
                <DropdownMenuItem @select="transfer.exportAs('cyclonedx', false)">CycloneDX BOM, secrets masked</DropdownMenuItem>
                <DropdownMenuItem v-if="transfer.canReveal.value" @select="transfer.exportAs('json', true)">JSON as recorded</DropdownMenuItem>
                <DropdownMenuItem v-if="transfer.canReveal.value" @select="transfer.exportAs('csv', true)">CSV as recorded</DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
            <DropdownMenu>
              <DropdownMenuTrigger as-child>
                <PButton variant="ghost" size="sm" :disabled="discovering || !vaults.active">{{ discovering ? 'Discovering…' : 'Discover' }}</PButton>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" class="w-72">
                <DropdownMenuItem @select="findSubdomains">Find subdomains · common names under in-scope domains</DropdownMenuItem>
                <DropdownMenuItem @select="collectCertificates">Collect certificates · TLS certificates and the names they cover</DropdownMenuItem>
                <DropdownMenuItem @select="probeServices">Probe web services · GET / of in-scope hosts, read what they run</DropdownMenuItem>
                <DropdownMenuItem @select="scanPorts">Scan ports · common TCP ports of in-scope hosts</DropdownMenuItem>
                <DropdownMenuItem @select="resolveNames">Resolve names · addresses of in-scope names</DropdownMenuItem>
                <DropdownMenuItem @select="analyzeScripts">Analyze scripts · endpoints named in captured JavaScript</DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem @select="rechecking = true">Re-check on a schedule…</DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
            <PButton variant="ghost" size="sm" :disabled="syncing || !vaults.active" @click="sync">{{ syncing ? 'Syncing…' : 'Sync' }}</PButton>
          </div>
        </header>

        <PAssetProviders v-if="looking" @done="() => assets.load()" @cancel="looking = false" />

        <PAssetRecheck v-if="rechecking && vaults.activeId !== null" :vault-id="vaults.activeId" @ran="() => assets.load()" @cancel="rechecking = false" />

        <PAssetImport
          v-if="importing"
          :run="transfer.importText"
          @done="(created) => { importing = false; ui.notify(`Imported ${created} new ${created === 1 ? 'asset' : 'assets'}`); assets.load() }"
          @cancel="importing = false"
        />

        <PAssetGraph v-if="mode === 'graph'" :filters="graphFilters" :active="assets.openId" @open="(id) => attempt(() => assets.open(id))" @filters="applyView" />


        <div v-if="mode === 'list'" class="p-assets__toolbar">
          <input v-model="search" type="search" spellcheck="false" placeholder="Search values" aria-label="Search assets" />
          <PSelect v-model="sort" :options="SORTS" size="sm" label="Sort assets" />
          <template v-if="picked.ids.size">
            <span class="p-assets__picked">{{ picked.ids.size }} selected</span>
            <PButton variant="ghost" size="sm" @click="bulk('accepted')">Accept</PButton>
            <PButton variant="ghost" size="sm" @click="bulk('ignored')">Ignore</PButton>
            <PButton variant="ghost" size="sm" @click="picked = emptySelection()">Clear</PButton>
          </template>
        </div>

        <PTableStatus
          v-if="mode === 'list'"
          :loading="assets.loading"
          :count="assets.items.length"
          :error="assets.error"
          :empty-title="assets.counts?.total ? 'Nothing matches' : 'No assets yet'"
          :empty-hint="assets.counts?.total ? 'Widen the review, scope or type filters, or clear the search.' : 'Capture traffic, run a scan or add targets, then Sync to build the inventory.'"
          @retry="attempt(assets.load)"
        >
          <div class="p-assets__card">
            <PAssetTable
              :assets="assets.items"
              :open-id="assets.openId"
              :selected="picked.ids"
              @open="(asset) => attempt(() => assets.open(asset.id))"
              @pick="(asset, order, shift) => (picked = clicked(picked, asset.id, order, shift))"
              @action="run"
            />
            <button v-if="assets.next" type="button" class="p-assets__more" :disabled="assets.loading" @click="attempt(assets.loadMore)">Load more</button>
          </div>
        </PTableStatus>
      </section>

      <PAssetInspector v-if="assets.detail" :asset="assets.detail" @review="(value) => attempt(() => assets.review([assets.detail!.id], value))" @fields="(value) => attempt(() => assets.setFields(assets.detail!.id, value))" @ownership="(value) => attempt(() => assets.setOwnership(assets.detail!.id, value))" @close="assets.open(null)" />
    </div>
  </PMainPanel>
</template>

<style scoped src="./assets-view.css"></style>

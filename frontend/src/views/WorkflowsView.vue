<script setup lang="ts">
/**
 * Workflows of the vault: governed chains of approved steps
 * (`docs/guides/workflows.md`). The list sits in the sidebar, each row
 * with its right-click menu; the open workflow shows its triggers, the
 * canvas with the selected step's configuration beside it, and below
 * either its runs or its version history. Changes stay a draft until
 * saved; saving makes a new version. A workflow with problems cannot
 * run, and the problems point at the step they concern.
 */

import { computed, onMounted, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import PWorkflowCanvas from '@/components/workflows/PWorkflowCanvas.vue'
import PWorkflowInspector from '@/components/workflows/PWorkflowInspector.vue'
import PWorkflowRuns from '@/components/workflows/PWorkflowRuns.vue'
import PWorkflowTemplates from '@/components/workflows/PWorkflowTemplates.vue'
import PWorkflowTriggers from '@/components/workflows/PWorkflowTriggers.vue'
import PWorkflowVersions from '@/components/workflows/PWorkflowVersions.vue'
import { workflowsApi } from '@/api/resources'
import type { NodeSpec, Workflow, WorkflowRun } from '@/api/workflowTypes'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { useWorkflowsStore } from '@/stores/workflows'
import { onMenuKey } from '@/utils/menuKey'
import { workflowMenu, type WorkflowAction } from '@/utils/menus/workflow'
import { NODE_GAP_Y, ORIGIN, freshId, position } from '@/utils/workflowGraph'

const CATEGORIES: [NodeSpec['category'], string][] = [['ingest', 'Ingest'], ['classify', 'Classify'], ['analyze', 'Analyze'], ['report', 'Report'], ['notify', 'Notify'], ['active', 'Active testing']]

const store = useWorkflowsStore()
const vaults = useVaultsStore()
const ui = useUiStore()

const selected = ref<string | null>(null)
const tab = ref<'runs' | 'versions'>('runs')
const showTemplates = ref<boolean>(false)
const confirming = ref<number | null>(null)
const focused = ref<WorkflowRun | null>(null)
const busy = ref<boolean>(false)

const selectedStep = computed(() => store.draft.find((step) => step.id === selected.value))
const grouped = computed(() => CATEGORIES.map(([key, title]) => ({ key, title, nodes: Object.values(store.nodes).filter((node) => node.category === key) })).filter((group) => group.nodes.length))
const runnable = computed<boolean>(() => Boolean(store.active) && !store.problems.length && !store.dirty)

onMounted(() => {
  void store.load().catch((error: unknown) => ui.fail(error))
})

async function open(id: number): Promise<void> {
  if (store.dirty && id !== store.activeId) {
    ui.notify('Save or discard the changes to this workflow first')

    return
  }

  selected.value = null
  showTemplates.value = false
  await store.open(id)
}

async function create(): Promise<void> {
  if (vaults.activeId === null) {
    return
  }

  try {
    const made = await workflowsApi.create(vaults.activeId, { name: `Workflow ${store.items.length + 1}`, steps: [{ id: 'select', kind: 'findings.select', x: ORIGIN.x, y: ORIGIN.y }], enabled: false })

    store.upsert(made)
    await open(made.id)
  } catch (error) {
    ui.fail(error)
  }
}

async function useTemplate(key: string): Promise<void> {
  if (vaults.activeId === null) {
    return
  }

  try {
    const made = await workflowsApi.fromTemplate(vaults.activeId, key)

    store.upsert(made)
    await open(made.id)
    ui.notify('Template copied, turned off until you turn it on')
  } catch (error) {
    ui.fail(error)
  }
}

function addStep(kind: string): void {
  if (!kind) {
    return
  }

  const bottom = Math.max(ORIGIN.y - NODE_GAP_Y, ...store.draft.map((step, index) => position(step, index).y))
  const id = freshId(store.draft, kind)

  store.draft = [...store.draft, { id, kind, x: ORIGIN.x, y: bottom + NODE_GAP_Y }]
  selected.value = id
  void store.check()
}

function setSteps(steps: typeof store.draft): void {
  store.draft = steps
  void store.check().catch(() => undefined)
}

function setTriggers(triggers: typeof store.draftTriggers): void {
  store.draftTriggers = triggers
  void store.check().catch(() => undefined)
}

async function save(): Promise<void> {
  busy.value = true

  try {
    const saved = await store.save()

    ui.notify(saved?.problems.length ? `Saved as version ${saved.version}; fix the problems before it can run` : `Saved as version ${saved?.version}`)
  } catch (error) {
    ui.fail(error)
  } finally {
    busy.value = false
  }
}

async function run(workflow: Workflow, dry: boolean): Promise<void> {
  try {
    store.upsertRun(await workflowsApi.start(workflow.vault_id, workflow.id, dry))
    tab.value = 'runs'
  } catch (error) {
    ui.fail(error)
  }
}

async function act(action: WorkflowAction, workflow: Workflow): Promise<void> {
  try {
    if (action === 'open') {
      await open(workflow.id)
    } else if (action === 'run' || action === 'dry') {
      if (workflow.id !== store.activeId) {
        await open(workflow.id)
      }

      await run(workflow, action === 'dry')
    } else if (action === 'toggle') {
      store.upsert(await workflowsApi.update(workflow.vault_id, workflow.id, { enabled: !workflow.enabled }))
    } else {
      confirming.value = workflow.id
    }
  } catch (error) {
    ui.fail(error)
  }
}

async function remove(workflow: Workflow): Promise<void> {
  try {
    await workflowsApi.remove(workflow.vault_id, workflow.id)
    confirming.value = null
    store.items = store.items.filter((item) => item.id !== workflow.id)

    if (store.activeId === workflow.id) {
      await store.open(store.items[0]?.id ?? null)
    }
  } catch (error) {
    ui.fail(error)
  }
}

async function rename(name: string): Promise<void> {
  const workflow = store.active

  if (!workflow || !name.trim() || name.trim() === workflow.name) {
    return
  }

  try {
    store.upsert(await workflowsApi.update(workflow.vault_id, workflow.id, { name: name.trim() }))
  } catch (error) {
    ui.fail(error)
  }
}

function rowKey(event: KeyboardEvent, workflow: Workflow): void {
  if (event.key === 'Delete') {
    event.preventDefault()
    confirming.value = workflow.id
  } else {
    onMenuKey(event)
  }
}
</script>

<template>
  <PSecondaryNav title="Workflows" :footer="`${store.items.filter((item) => item.enabled).length} on · ${store.items.length} total`">
    <template #action>
      <button type="button" class="p-wf__new" aria-label="New workflow" title="New workflow" @click="create"><PIcon name="plus" :size="12" /></button>
    </template>

    <template v-for="workflow in store.items" :key="workflow.id">
      <div v-if="confirming === workflow.id" class="p-wf__confirm" role="group" :aria-label="`Delete ${workflow.name}?`">
        <span>Delete “{{ workflow.name }}” and its runs?</span>
        <PButton size="sm" variant="primary" @click="remove(workflow)">Delete</PButton>
        <PButton size="sm" variant="ghost" @click="confirming = null">Keep</PButton>
      </div>

      <ContextMenu v-else :modal="false">
        <ContextMenuTrigger as-child>
          <PNavRow
            :active="workflow.id === store.activeId"
            :label="workflow.name"
            :sub="`${workflow.enabled ? 'On' : 'Off'} · v${workflow.version} · ${workflow.steps.length} steps${workflow.problems.length ? ' · needs fixing' : ''}`"
            @click="open(workflow.id)"
            @keydown="rowKey($event, workflow)"
          >
            <template #leading><PIcon :name="workflow.enabled ? 'workflow' : 'pause'" :size="12" /></template>
          </PNavRow>
        </ContextMenuTrigger>
        <PObjectMenu :items="workflowMenu(workflow)" :label="workflow.name" @pick="(action: WorkflowAction) => act(action, workflow)" />
      </ContextMenu>
    </template>

    <button type="button" class="p-wf__templates-link" @click="showTemplates = true">Templates</button>
  </PSecondaryNav>

  <PMainPanel>
    <div v-if="showTemplates || (!store.loading && !store.items.length)" class="p-wf">
      <header class="p-wf__head">
        <div>
          <h1>Start from a template</h1>
          <p>Workflows chain approved steps: they read and classify findings, prepare reports and notify you. Active testing stops for your approval, and nothing runs beyond the vault scope and its engagement rules.</p>
        </div>
        <PButton variant="ghost" @click="create">Blank workflow</PButton>
      </header>
      <PWorkflowTemplates :templates="store.templates" @use="useTemplate" />
    </div>

    <div v-else-if="store.active" class="p-wf">
      <header class="p-wf__head">
        <div class="p-wf__title">
          <input class="p-wf__name" :value="store.active.name" aria-label="Workflow name" maxlength="120" @change="rename(($event.target as HTMLInputElement).value)">
          <PWorkflowTriggers :triggers="store.draftTriggers" :events="store.events" @update:triggers="setTriggers" />
        </div>

        <div class="p-wf__tools">
          <select class="p-wf__add" aria-label="Add a step" :value="''" @change="addStep(($event.target as HTMLSelectElement).value); ($event.target as HTMLSelectElement).value = ''">
            <option value="" disabled>+ Add step</option>
            <optgroup v-for="group in grouped" :key="group.key" :label="group.title">
              <option v-for="node in group.nodes" :key="node.kind" :value="node.kind">{{ node.title }}</option>
            </optgroup>
          </select>
          <PButton v-if="store.dirty" variant="ghost" @click="store.reset(store.active)">Discard</PButton>
          <PButton v-if="store.dirty" variant="accent" :disabled="busy" @click="save">Save version {{ store.active.version + 1 }}</PButton>
          <template v-else>
            <PButton variant="ghost" :disabled="!runnable" @click="run(store.active, true)">Dry run</PButton>
            <PButton v-if="store.active.enabled" variant="accent" :disabled="!runnable" @click="run(store.active, false)">Run</PButton>
            <PButton v-else variant="accent" @click="act('toggle', store.active)">Turn on</PButton>
          </template>
        </div>
      </header>

      <p v-if="store.problems.length" class="p-wf__problems" role="status">
        {{ store.problems.length }} problem{{ store.problems.length === 1 ? '' : 's' }} to fix before it can run: {{ store.problems[0]!.message }}<template v-if="store.problems[0]!.step"> ({{ store.problems[0]!.step }})</template>
      </p>

      <div class="p-wf__board">
        <PWorkflowCanvas
          :steps="store.draft"
          :nodes="store.nodes"
          :problems="store.problems"
          :selected="selected"
          :states="focused && focused.version === store.active.version ? focused.state : undefined"
          @update:steps="setSteps"
          @select="selected = $event"
        />
        <PWorkflowInspector v-if="selectedStep" :step="selectedStep" :spec="store.nodes[selectedStep.kind]" :steps="store.draft" :problems="store.problems" @update:steps="setSteps" />
      </div>

      <section class="p-wf__below">
        <div class="p-wf__tabs" role="tablist">
          <button type="button" role="tab" :aria-selected="tab === 'runs'" @click="tab = 'runs'">Runs</button>
          <button type="button" role="tab" :aria-selected="tab === 'versions'" @click="tab = 'versions'">Versions</button>
        </div>
        <PWorkflowRuns v-if="tab === 'runs'" @focus="focused = $event" />
        <PWorkflowVersions v-else :workflow="store.active" />
      </section>
    </div>
  </PMainPanel>
</template>

<style scoped>
.p-wf {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 28px 36px;
  overflow: auto;
}

.p-wf__head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
}

.p-wf__head h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.p-wf__head p {
  max-width: 640px;
  margin: 6px 0 0;
  font-size: 13px;
  line-height: 1.55;
  color: var(--fg-muted);
}

.p-wf__title {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.p-wf__name {
  padding: 2px 6px;
  margin-left: -6px;
  border: 0;
  border-radius: var(--r-2);
  background: transparent;
  font: inherit;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--fg);
}

.p-wf__name:hover,
.p-wf__name:focus-visible {
  background: var(--surface-2);
  outline: none;
}

.p-wf__tools {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: none;
}

.p-wf__add {
  height: 30px;
  padding: 0 10px;
  border: 0;
  border-radius: var(--r-2);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  font: inherit;
  font-size: 12.5px;
  color: var(--fg);
}

.p-wf__problems {
  margin: 0;
  padding: 8px 12px;
  border-radius: var(--r-2);
  background: color-mix(in srgb, var(--danger, #d4655a) 12%, transparent);
  font-size: 12.5px;
  color: var(--fg);
}

.p-wf__board {
  display: flex;
  flex: none;
  gap: 14px;
  height: clamp(440px, 62vh, 720px);
}

.p-wf__below {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.p-wf__tabs {
  display: flex;
  gap: 4px;
}

.p-wf__tabs button {
  padding: 5px 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-wf__tabs button[aria-selected='true'] {
  background: var(--surface-2);
  color: var(--fg);
}

.p-wf__new {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: var(--r-2);
  color: var(--fg-muted);
}

.p-wf__new:hover {
  background: var(--surface-2);
  color: var(--fg);
}

.p-wf__templates-link {
  margin: 10px 12px;
  font-size: 12px;
  text-align: left;
  color: var(--fg-faint);
}

.p-wf__templates-link:hover {
  color: var(--fg);
}

.p-wf__confirm {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  font-size: 12px;
  color: var(--fg);
}

@media (max-width: 639.98px) {
  .p-wf {
    padding-left: 14px;
    padding-right: 14px;
  }
}
</style>

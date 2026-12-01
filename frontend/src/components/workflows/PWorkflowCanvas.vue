<script setup lang="ts">
/**
 * The workflow canvas. Steps are cards that run top to bottom, with
 * typed input ports on their top edge and output ports on their bottom
 * edge; wires run from an output down to an input of the same type on a
 * later step. Click an output, then a
 * matching input to connect (inputs that cannot take it are dimmed);
 * click a wire to remove it. Drag a card by its header to move it:
 * steps run top to bottom, so moving a card above its source drops that
 * wire. Steps the definition check flags carry a red edge. Every card
 * has the same actions on right click; Delete removes the selected one.
 */

import { computed, ref } from 'vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { NodeSpec, WorkflowProblem, WorkflowStep } from '@/api/workflowTypes'
import { stepMenu, type StepAction } from '@/utils/menus/workflow'
import { NODE_WIDTH, canConnect, edges, ordered, position, withoutStep } from '@/utils/workflowGraph'

const props = defineProps<{
  steps:    WorkflowStep[]
  nodes:    Record<string, NodeSpec>
  problems: WorkflowProblem[]
  selected: string | null
  states?:  Record<string, { status: string }>
}>()

const emit = defineEmits<{
  'update:steps': [steps: WorkflowStep[]]
  select:         [id: string | null]
}>()

const HEIGHT = 86

const pending = ref<{ step: string; output: string } | null>(null)
const dragging = ref<{ id: string; dx: number; dy: number } | null>(null)
const surface = ref<HTMLElement | null>(null)

const placed = computed(() => props.steps.map((step, index) => ({ step, spec: props.nodes[step.kind], at: position(step, index) })))

function height(_spec: NodeSpec | undefined): number {
  return HEIGHT
}

function slot(index: number, count: number): number {
  return Math.round(((index + 1) * NODE_WIDTH) / (count + 1))
}

const size = computed(() => ({
  width: Math.max(760, ...placed.value.map((item) => item.at.x + NODE_WIDTH + 80)),
  height: Math.max(420, ...placed.value.map((item) => item.at.y + height(item.spec) + 80)),
}))

const flagged = computed<Set<string>>(() => new Set(props.problems.map((item) => item.step).filter((step): step is string => Boolean(step))))

function anchor(id: string, side: 'in' | 'out', port: string): { x: number; y: number } | null {
  const item = placed.value.find((entry) => entry.step.id === id)

  if (!item || !item.spec) {
    return null
  }

  const list = side === 'in' ? item.spec.inputs : item.spec.outputs
  const index = list.findIndex((entry) => entry.name === port)

  if (index < 0) {
    return null
  }

  return { x: item.at.x + slot(index, list.length), y: item.at.y + (side === 'out' ? HEIGHT : 0) }
}

const wires = computed(() => edges(props.steps).map((edge) => {
  const from = anchor(edge.from, 'out', edge.output)
  const to = anchor(edge.to, 'in', edge.input)

  if (!from || !to) {
    return null
  }

  const bend = Math.max(30, Math.abs(to.y - from.y) / 2)

  return { ...edge, key: `${edge.to}.${edge.input}`, path: `M ${from.x} ${from.y} C ${from.x} ${from.y + bend}, ${to.x} ${to.y - bend}, ${to.x} ${to.y}` }
}).filter((wire): wire is NonNullable<typeof wire> => wire !== null))

function update(steps: WorkflowStep[]): void {
  emit('update:steps', steps)
}

function pickOutput(step: string, output: string): void {
  pending.value = pending.value?.step === step && pending.value.output === output ? null : { step, output }
}

function accepts(step: string, input: string): boolean {
  return pending.value !== null && canConnect(props.steps, props.nodes, pending.value.step, pending.value.output, step, input)
}

function pickInput(step: string, input: string): void {
  if (!pending.value || !accepts(step, input)) {
    return
  }

  const source = `${pending.value.step}.${pending.value.output}`

  update(props.steps.map((item) => (item.id === step ? { ...item, inputs: { ...(item.inputs ?? {}), [input]: source } } : item)))
  pending.value = null
}

function disconnect(step: string, input: string): void {
  update(props.steps.map((item) => {
    if (item.id !== step) {
      return item
    }

    const { [input]: _gone, ...rest } = item.inputs ?? {}

    return { ...item, inputs: rest }
  }))
}

function grab(event: PointerEvent, id: string, x: number, y: number): void {
  const box = surface.value?.getBoundingClientRect()

  if (!box) {
    return
  }

  dragging.value = { id, dx: event.clientX - box.left - x, dy: event.clientY - box.top - y }
  ;(event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId)
  emit('select', id)
}

function move(event: PointerEvent): void {
  const box = surface.value?.getBoundingClientRect()

  if (!dragging.value || !box) {
    return
  }

  const x = Math.max(8, Math.round((event.clientX - box.left - dragging.value.dx) / 8) * 8)
  const y = Math.max(8, Math.round((event.clientY - box.top - dragging.value.dy) / 8) * 8)
  const id = dragging.value.id

  update(props.steps.map((item) => (item.id === id ? { ...item, x, y } : item)))
}

function drop(): void {
  if (dragging.value) {
    dragging.value = null
    update(ordered(props.steps))
  }
}

function act(action: StepAction, id: string): void {
  if (action === 'configure') {
    emit('select', id)
  } else if (action === 'disconnect') {
    update(props.steps.map((item) => (item.id === id ? { ...item, inputs: {} } : item)))
  } else {
    update(withoutStep(props.steps, id))
    emit('select', null)
  }
}

function key(event: KeyboardEvent, id: string): void {
  if (event.key === 'Delete' || event.key === 'Backspace') {
    event.preventDefault()
    act('delete', id)
  } else if (event.key === 'Enter') {
    emit('select', id)
  }
}
</script>

<template>
  <div class="p-wfc" :class="{ 'is-wiring': pending }" @keydown.esc="pending = null">
    <div ref="surface" class="p-wfc__surface" :style="{ width: `${size.width}px`, height: `${size.height}px` }" @pointermove="move" @pointerup="drop" @click.self="emit('select', null); pending = null">
      <svg class="p-wfc__wires" :width="size.width" :height="size.height" aria-hidden="true">
        <g v-for="wire in wires" :key="wire.key" class="p-wfc__wire" @click="disconnect(wire.to, wire.input)">
          <path :d="wire.path" class="p-wfc__hit" />
          <path :d="wire.path" class="p-wfc__line" />
        </g>
      </svg>

      <ContextMenu v-for="item in placed" :key="item.step.id" :modal="false">
        <ContextMenuTrigger as-child>
          <article
            class="p-wfc__node"
            :class="{ 'is-selected': selected === item.step.id, 'is-flagged': flagged.has(item.step.id), [`is-${states?.[item.step.id]?.status ?? 'idle'}`]: true }"
            :style="{ left: `${item.at.x}px`, top: `${item.at.y}px`, width: `${NODE_WIDTH}px`, minHeight: `${height(item.spec)}px` }"
            :data-category="item.spec?.category ?? 'unknown'"
            tabindex="0"
            :aria-label="`${item.spec?.title ?? item.step.kind} (${item.step.id})`"
            @click.stop="emit('select', item.step.id)"
            @keydown="key($event, item.step.id)"
          >
            <header class="p-wfc__head" @pointerdown="grab($event, item.step.id, item.at.x, item.at.y)">
              <span class="p-wfc__dot" aria-hidden="true" />
              <strong>{{ item.spec?.title ?? item.step.kind }}</strong>
              <small v-if="item.spec?.risk === 'approval'" class="p-wfc__badge" title="Stops for your approval">approval</small>
              <code>{{ item.step.id }}</code>
            </header>

            <button
              v-for="(port, index) in item.spec?.inputs ?? []"
              :key="`in-${port.name}`"
              type="button"
              class="p-wfc__port is-in"
              :class="{ 'is-open': pending && accepts(item.step.id, port.name), 'is-wired': item.step.inputs?.[port.name] }"
              :style="{ left: `${slot(index, item.spec!.inputs.length)}px` }"
              :disabled="pending !== null && !accepts(item.step.id, port.name)"
              :aria-label="`Input ${port.name} (${port.type})`"
              :title="`${port.name}: ${port.type}${port.optional ? ' (optional)' : ''}`"
              @click.stop="pickInput(item.step.id, port.name)"
            />

            <div class="p-wfc__labels">
              <span v-if="item.spec?.inputs.length" class="p-wfc__in">in <b v-for="port in item.spec.inputs" :key="port.name">{{ port.name }}{{ port.optional ? '?' : '' }}</b></span>
              <span v-if="item.spec?.outputs.length" class="p-wfc__out">out <b v-for="port in item.spec.outputs" :key="port.name">{{ port.name }}</b></span>
              <span v-if="!item.spec?.inputs.length && !item.spec?.outputs.length" class="p-wfc__in">no inputs or outputs</span>
            </div>

            <button
              v-for="(port, index) in item.spec?.outputs ?? []"
              :key="`out-${port.name}`"
              type="button"
              class="p-wfc__port is-out"
              :class="{ 'is-active': pending?.step === item.step.id && pending.output === port.name }"
              :style="{ left: `${slot(index, item.spec!.outputs.length)}px` }"
              :aria-label="`Output ${port.name} (${port.type}); then choose an input`"
              :title="`${port.name}: ${port.type}`"
              @click.stop="pickOutput(item.step.id, port.name)"
            />
          </article>
        </ContextMenuTrigger>
        <PObjectMenu :items="stepMenu()" :label="item.spec?.title ?? item.step.kind" @pick="(action: StepAction) => act(action, item.step.id)" />
      </ContextMenu>
    </div>

    <p v-if="pending" class="p-wfc__hint" role="status">Choose an input of type {{ nodes[steps.find((step) => step.id === pending!.step)?.kind ?? '']?.outputs.find((port) => port.name === pending!.output)?.type }} on a later step · Esc to stop</p>
  </div>
</template>

<style scoped>
.p-wfc {
  position: relative;
  flex: 1;
  min-height: 420px;
  overflow: auto;
  border-radius: var(--r-3);
  background:
    radial-gradient(circle at 1px 1px, var(--line) 1px, transparent 0) 0 0 / 16px 16px,
    var(--surface-1);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-wfc__surface {
  position: relative;
}

.p-wfc__wires {
  position: absolute;
  inset: 0;
  overflow: visible;
}

.p-wfc__line {
  fill: none;
  stroke: var(--fg-faint);
  stroke-width: 1.5;
  pointer-events: none;
}

.p-wfc__hit {
  fill: none;
  stroke: transparent;
  stroke-width: 12;
  cursor: pointer;
}

.p-wfc__wire:hover .p-wfc__line {
  stroke: var(--danger, #d4655a);
  stroke-dasharray: 4 3;
}

.p-wfc__node {
  position: absolute;
  display: flex;
  flex-direction: column;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line), 0 1px 2px rgb(0 0 0 / 12%);
  outline: none;
  transition: box-shadow var(--dur) var(--ease);
}

.p-wfc__node.is-selected,
.p-wfc__node:focus-visible {
  box-shadow: inset 0 0 0 1.5px var(--accent), 0 4px 14px rgb(0 0 0 / 18%);
}

.p-wfc__node.is-flagged {
  box-shadow: inset 0 0 0 1.5px var(--danger, #d4655a);
}

.p-wfc__node.is-succeeded .p-wfc__dot {
  background: var(--success, #6fa86a);
}

.p-wfc__node.is-failed .p-wfc__dot {
  background: var(--danger, #d4655a);
}

.p-wfc__node.is-awaiting_approval .p-wfc__dot {
  background: var(--warning, #d9a441);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--warning, #d9a441) 30%, transparent);
}

.p-wfc__head {
  display: flex;
  align-items: center;
  gap: 7px;
  height: 36px;
  padding: 0 10px 0 12px;
  border-bottom: 1px solid var(--line-soft);
  cursor: grab;
  touch-action: none;
  user-select: none;
}

.p-wfc__head:active {
  cursor: grabbing;
}

.p-wfc__head strong {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
  text-overflow: ellipsis;
  color: var(--fg);
}

.p-wfc__head code {
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--fg-faint);
}

.p-wfc__dot {
  width: 7px;
  height: 7px;
  flex: none;
  border-radius: 50%;
  background: var(--fg-faint);
}

[data-category='ingest'] .p-wfc__head { box-shadow: inset 3px 0 0 var(--cat-ingest, #6b8fb5); }
[data-category='classify'] .p-wfc__head { box-shadow: inset 3px 0 0 var(--cat-classify, #9a7fb8); }
[data-category='analyze'] .p-wfc__head { box-shadow: inset 3px 0 0 var(--cat-analyze, #6fa38f); }
[data-category='report'] .p-wfc__head { box-shadow: inset 3px 0 0 var(--accent); }
[data-category='notify'] .p-wfc__head { box-shadow: inset 3px 0 0 var(--fg-faint); }
[data-category='active'] .p-wfc__head { box-shadow: inset 3px 0 0 var(--warning, #d9a441); }

.p-wfc__head {
  border-top-left-radius: var(--r-3);
}

.p-wfc__badge {
  padding: 1px 6px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--warning, #d9a441) 18%, transparent);
  font-size: 10px;
  color: var(--warning-text, var(--fg));
}

.p-wfc__labels {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 8px 12px 10px;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-wfc__labels b {
  margin-left: 6px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 400;
  color: var(--fg-muted);
}

.p-wfc__port {
  position: absolute;
  z-index: 1;
  width: 12px;
  height: 12px;
  padding: 0;
  border: 1.5px solid var(--fg-faint);
  border-radius: 50%;
  background: var(--surface-2);
  cursor: pointer;
  transform: translate(-50%, -50%);
}

.p-wfc__port.is-in {
  top: 0;
}

.p-wfc__port.is-out {
  top: 100%;
}

.p-wfc__port.is-wired,
.p-wfc__port.is-active {
  border-color: var(--accent);
  background: var(--accent);
}

.p-wfc__port.is-open {
  border-color: var(--accent);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--accent) 25%, transparent);
}

.p-wfc__port:disabled {
  opacity: 0.25;
  cursor: not-allowed;
}

.p-wfc__port:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.p-wfc__hint {
  position: sticky;
  bottom: 10px;
  left: 10px;
  display: inline-block;
  margin: 0 10px 10px;
  padding: 6px 10px;
  border-radius: var(--r-2);
  background: var(--surface-3, var(--surface-2));
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12px;
  color: var(--fg-muted);
}
</style>

<script setup lang="ts">
/**
 * One connection: a model provider (Standard AI) or a Bridge token with
 * the agent that connected with it. The first line names it, with its
 * type and status; the second says the model or client, the permission
 * preset and the last activity, the full access summary and endpoint in
 * its tooltip. The endpoint (host or token prefix) sits on the right as
 * a mono chip. The ⋯ menu and a right click (or Shift+F10 / the menu key
 * on the focused row) offer the same actions; deleting and revoking ask
 * again in the row.
 */

import { computed, ref, toRef } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import { DropdownMenu, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useConnectionRow } from '@/composables/useConnectionRow'
import { t } from '@/i18n'
import { relative } from '@/utils/connections/expiry'
import { type ConnectionRow, KIND_LABELS } from '@/utils/connections/unified'
import PAiRowMenu from './PAiRowMenu.vue'
import { openContextMenu } from './rowKeys'
import './ai.css'

interface Props {
  row: ConnectionRow
}

const props = defineProps<Props>()

const { items, dead, busy, confirming, question, verb, edit, run, finish } = useConnectionRow(toRef(props, 'row'))

const element = ref<HTMLElement | null>(null)

const active = computed<string>(() => props.row.lastActivity ? t('ai.row.active', { when: relative(props.row.lastActivity) }) : t('ai.row.noActivity'))
const tooltip = computed<string>(() => [props.row.client, props.row.detail, props.row.access, active.value].join('\n'))
</script>

<template>
  <ContextMenu :modal="false" :disabled="dead || confirming">
    <ContextMenuTrigger as-child>
      <article ref="element" role="listitem" class="p-ai-row" :class="{ 'is-dead': dead, 'is-off': row.status.tone === 'off' }" :data-kind="row.kind">
        <span class="p-ai-row__icon" aria-hidden="true"><PIcon :name="row.kind === 'standard' ? 'cpu' : 'plug'" :size="15" /></span>

        <button
          type="button"
          class="p-ai-row__main"
          :disabled="dead"
          :title="tooltip"
          :aria-label="t('ai.row.edit', { name: row.name })"
          @click="edit"
          @keydown="openContextMenu($event, element)"
        >
          <span class="p-ai-row__title">
            <strong>{{ row.name }}</strong>
            <span class="p-ai-kind-badge" :data-kind="row.kind">{{ KIND_LABELS[row.kind] }}</span>
            <span class="p-ai-status" :class="`is-${row.status.tone}`"><i aria-hidden="true" />{{ row.status.text }}</span>
          </span>

          <span class="p-ai-row__meta">
            <span :class="{ 'p-conn-mono': row.kind === 'standard' }">{{ row.client }}</span>
            <span>{{ row.preset }}</span>
            <span>{{ active }}</span>
          </span>
        </button>

        <div v-if="confirming" class="p-ai-row__confirm" role="alert">
          <span>{{ question }}</span>
          <PButton variant="ghost" size="sm" @click="confirming = false">{{ t('common.actions.keep') }}</PButton>
          <PButton variant="secondary" size="sm" class="p-conn-danger" :disabled="busy" @click="finish">{{ verb }}</PButton>
        </div>

        <template v-else>
          <code class="p-ai-chip" :title="row.kind === 'bridge' ? t('ai.row.tokenPrefix') : t('ai.row.endpoint')">{{ row.detail }}</code>

          <DropdownMenu v-if="!dead">
            <DropdownMenuTrigger as-child>
              <button type="button" class="p-ai-row__more" :aria-label="t('ai.row.actions', { name: row.name })" :disabled="busy">
                <PIcon name="more" :size="16" />
              </button>
            </DropdownMenuTrigger>

            <PAiRowMenu :name="row.name" :items="items" variant="dropdown" @pick="run" />
          </DropdownMenu>

          <span v-else class="p-ai-row__more" aria-hidden="true" />
        </template>
      </article>
    </ContextMenuTrigger>

    <PAiRowMenu :name="row.name" :items="items" variant="context" @pick="run" />
  </ContextMenu>
</template>

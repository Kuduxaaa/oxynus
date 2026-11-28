<script setup lang="ts">
/**
 * What will be shared with a model provider, before the first message of
 * a conversation (and before any message attaching sensitive references):
 * where it goes, the redacted view of this window the model receives,
 * the attached references as ids with the sensitive ones marked, and the
 * functions it may call (and how many of them ask first). Nothing leaves
 * Phantom until Confirm.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useAgentShareStore } from '@/stores/agentShare'
import type { WorkspaceContext } from '@/api/bridgeTypes'
import { contextPieces } from '@/utils/agent/contextSummary'
import './agent-share.css'

const share = useAgentShareStore()

const preview = computed(() => share.request?.preview ?? null)
const first = computed<boolean>(() => share.request?.reason === 'first')
const pieces = computed<string[]>(() => (preview.value?.context ? contextPieces(preview.value.context as unknown as WorkspaceContext) : []))
const sensitive = computed(() => preview.value?.refs.filter((ref) => ref.sensitive && ref.visible) ?? [])
</script>

<template>
  <section v-if="preview" class="p-share" role="dialog" aria-modal="false" :aria-label="`What ${preview.display_name} will receive`">
    <header class="p-share__head">
      <PIcon :name="preview.mode === 'local' ? 'lock' : 'eye'" :size="14" />
      <strong>{{ first ? `Before the first message to ${preview.display_name}` : 'Sensitive references attached' }}</strong>
      <span class="p-share__dest">{{ preview.mode === 'local' ? 'Local' : 'Leaves this machine' }} · <code>{{ preview.destination }}</code></span>
    </header>

    <dl class="p-share__facts">
      <dt>Context</dt>
      <dd v-if="preview.context_shared">{{ pieces.join(' · ') || 'This window' }}<template v-if="preview.redacted">, credentials masked</template></dd>
      <dd v-else>Nothing from this window</dd>

      <dt>Attached</dt>
      <dd v-if="preview.refs.length">
        <span v-for="ref in preview.refs" :key="`${ref.kind}:${ref.id}`" class="p-share__ref" :class="{ 'is-sensitive': ref.sensitive, 'is-hidden': !ref.visible }">
          {{ ref.kind }} {{ ref.id }}<template v-if="!ref.visible"> · not granted</template><template v-else-if="ref.sensitive"> · sensitive</template>
        </span>
      </dd>
      <dd v-else>No references</dd>

      <dt>Functions</dt>
      <dd>{{ preview.tools_offered }} it may call; {{ preview.tools_ask ? `${preview.tools_ask} wait for your approval` : 'all read-only' }}</dd>
    </dl>

    <p class="p-share__note">
      References are ids, never content: the model reads them through functions under its grants, with the same redaction as MCP. <span v-if="sensitive.length">Confirming also approves sending the {{ sensitive.length }} sensitive {{ sensitive.length === 1 ? 'reference' : 'references' }} above.</span>
    </p>

    <footer class="p-share__actions">
      <PButton variant="ghost" size="sm" @click="share.decide(false)">Cancel</PButton>
      <PButton variant="accent" size="sm" @click="share.decide(true)">{{ first ? 'Confirm and send' : 'Send with them' }}</PButton>
    </footer>
  </section>
</template>

<script setup lang="ts">
/**
 * What will be shared with a model provider before a message attaching
 * sensitive references (captured traffic, WebSocket frames, Repeater
 * sends, files): where it goes, the redacted view of this window the
 * model receives, the attached references with the sensitive ones
 * marked, and the functions it may call. Nothing leaves Phantom until
 * Send with them.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { t, tn } from '@/i18n'
import { formatNumber } from '@/i18n/format'
import { useAgentShareStore } from '@/stores/agentShare'
import type { WorkspaceContext } from '@/api/bridgeTypes'
import { contextPieces } from '@/utils/agent/contextSummary'
import './agent-share.css'

const share = useAgentShareStore()

const preview = computed(() => share.request?.preview ?? null)
const pieces = computed<string[]>(() => (preview.value?.context ? contextPieces(preview.value.context as unknown as WorkspaceContext) : []))
const sensitive = computed(() => preview.value?.refs.filter((ref) => ref.sensitive && ref.visible) ?? [])
</script>

<template>
  <section v-if="preview" class="p-share" role="dialog" aria-modal="false" :aria-label="t('agent.share.aria', { name: preview.display_name })">
    <header class="p-share__head">
      <PIcon :name="preview.mode === 'local' ? 'lock' : 'eye'" :size="14" />
      <strong>{{ t('agent.share.sensitive') }}</strong>
      <span class="p-share__dest">{{ preview.mode === 'local' ? t('agent.share.local') : t('agent.share.leaves') }} · <code>{{ preview.destination }}</code></span>
    </header>

    <dl class="p-share__facts">
      <dt>{{ t('agent.share.context') }}</dt>
      <dd v-if="preview.context_shared">{{ pieces.join(' · ') || t('agent.share.thisWindow') }}<template v-if="preview.redacted">{{ t('agent.share.masked') }}</template></dd>
      <dd v-else>{{ t('agent.share.nothing') }}</dd>

      <dt>{{ t('agent.share.attached') }}</dt>
      <dd v-if="preview.refs.length">
        <span v-for="ref in preview.refs" :key="`${ref.kind}:${ref.id}`" class="p-share__ref" :class="{ 'is-sensitive': ref.sensitive, 'is-hidden': !ref.visible }">
          {{ ref.kind }} {{ ref.id }}<template v-if="!ref.visible">{{ t('agent.share.notGranted') }}</template><template v-else-if="ref.sensitive">{{ t('agent.share.sensitiveRef') }}</template>
        </span>
      </dd>
      <dd v-else>{{ t('agent.share.noRefs') }}</dd>

      <dt>{{ t('agent.share.functions') }}</dt>
      <dd>{{ t('agent.share.functionsLine', { offered: formatNumber(preview.tools_offered), ask: preview.tools_ask ? tn('agent.share.waitApproval', preview.tools_ask) : t('agent.share.allReadOnly') }) }}</dd>
    </dl>

    <p v-if="sensitive.length" class="p-share__note">{{ tn('agent.share.confirmSensitive', sensitive.length) }}</p>

    <footer class="p-share__actions">
      <PButton variant="ghost" size="sm" @click="share.decide(false)">{{ t('common.actions.cancel') }}</PButton>
      <PButton variant="accent" size="sm" @click="share.decide(true)">{{ t('agent.share.sendWith') }}</PButton>
    </footer>
  </section>
</template>

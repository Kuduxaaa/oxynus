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
import { t, tn } from '@/i18n'
import { formatNumber } from '@/i18n/format'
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
  <section v-if="preview" class="p-share" role="dialog" aria-modal="false" :aria-label="t('agent.share.aria', { name: preview.display_name })">
    <header class="p-share__head">
      <PIcon :name="preview.mode === 'local' ? 'lock' : 'eye'" :size="14" />
      <strong>{{ first ? t('agent.share.first', { name: preview.display_name }) : t('agent.share.sensitive') }}</strong>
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

    <p class="p-share__note">
      {{ t('agent.share.note') }} <span v-if="sensitive.length">{{ tn('agent.share.confirmSensitive', sensitive.length) }}</span>
    </p>

    <footer class="p-share__actions">
      <PButton variant="ghost" size="sm" @click="share.decide(false)">{{ t('common.actions.cancel') }}</PButton>
      <PButton variant="accent" size="sm" @click="share.decide(true)">{{ first ? t('agent.share.confirm') : t('agent.share.sendWith') }}</PButton>
    </footer>
  </section>
</template>

<script setup lang="ts">
/**
 * Response card of the Repeater: the send error, the backend failure, the
 * response itself, a skeleton while sending, or a hint before the first
 * send.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import PMessageView from '@/components/proxy/message/PMessageView.vue'
import PRequestFailure from '@/components/proxy/PRequestFailure.vue'
import { formatBytes } from '@/utils/format'
import { responseHead } from '@/utils/httpMessage'
import type { RepeaterTab } from '@/utils/repeater'

interface Props {
  tab: RepeaterTab
}

defineProps<Props>()
</script>

<template>
  <section>
    <div v-if="tab.error" class="p-repeater__state is-err">
      <PIcon name="close" :size="14" />
      {{ tab.error }}
    </div>

    <PRequestFailure v-else-if="tab.response?.error" :error="tab.response.error" :host="tab.response.host" />

    <template v-else-if="tab.response">
      <PMessageView
        :flow-id="tab.response.id"
        part="response"
        :label="`Response · ${tab.response.duration_ms ?? 0} ms · ${formatBytes(tab.response.response_size)}`"
        :head="responseHead(tab.response)"
        :body="tab.response.response_body"
        :mime="tab.response.mime_type"
      />
    </template>

    <div v-else-if="tab.sending" class="p-repeater__loading">
      <div v-for="line in 8" :key="line" class="phantom-skeleton" :style="{ width: `${90 - line * 7}%` }" />
    </div>

    <div v-else class="p-repeater__state">Send the request to see the response.</div>
  </section>
</template>

<style scoped>
.p-repeater__state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px;
  font-size: 13px;
  color: var(--fg-faint);
  text-align: center;
}

.p-repeater__state.is-err {
  color: var(--err);
}

.p-repeater__loading {
  display: grid;
  gap: 10px;
  padding: 18px 16px;
}

.p-repeater__loading > * {
  height: 12px;
}
</style>

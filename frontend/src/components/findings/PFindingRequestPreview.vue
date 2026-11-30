<script setup lang="ts">
/**
 * One linked request shown in place under its row: the request and the
 * response in the shared message viewer (credentials masked until
 * revealed). Loaded when opened.
 */

import { onMounted, ref } from 'vue'
import PMessageView from '@/components/proxy/message/PMessageView.vue'
import { proxyApi } from '@/api/resources'
import type { FlowDetail } from '@/api/types'
import { useVaultsStore } from '@/stores/vaults'
import { requestHead, responseHead } from '@/utils/httpMessage'

const props = defineProps<{ flowId: number }>()

const vaults = useVaultsStore()

const flow = ref<FlowDetail | null>(null)
const missing = ref<boolean>(false)

onMounted(async () => {
  if (vaults.activeId === null) return

  try {
    flow.value = await proxyApi.flow(vaults.activeId, props.flowId)
  } catch {
    missing.value = true
  }
})
</script>

<template>
  <div class="p-request-preview">
    <p v-if="missing" class="p-request-preview__missing">This request is no longer in the history.</p>
    <p v-else-if="!flow" class="p-request-preview__missing">Loading…</p>
    <template v-else>
      <PMessageView label="Request" :head="requestHead(flow)" :body="flow.request_body" :flow-id="flow.id" part="request" />
      <PMessageView label="Response" :head="responseHead(flow)" :body="flow.response_body" :mime="flow.mime_type" :flow-id="flow.id" part="response" empty-text="No response was recorded" />
    </template>
  </div>
</template>

<style scoped>
.p-request-preview {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  max-height: 420px;
  margin: 4px 0 8px 54px;
  overflow: auto;
}

.p-request-preview__missing {
  grid-column: 1 / -1;
  margin: 0;
  font-size: 12px;
  color: var(--fg-faint);
}
</style>

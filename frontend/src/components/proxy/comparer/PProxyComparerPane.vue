<script setup lang="ts">
/**
 * Comparer: a side-by-side diff of two captured exchanges.
 *
 * Flows are picked from history (right click → Compare). Requests or
 * responses are compared as full messages or bodies only. Changed lines
 * are paired and the exact characters that differ are highlighted.
 * Spacing differences can be ignored, noisy headers (Date, request ids)
 * left out, and long unchanged stretches fold away. Credentials in
 * headers are masked until revealed, and very long header values fold to
 * one line. Both sides live in one scroll container, so they always move
 * together. Secrets are masked with the shared redaction service; the
 * diff itself always runs on the original text, so masking never hides
 * or invents a difference.
 */

import { ref } from 'vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PComparerControls from './PComparerControls.vue'
import PComparerRows from './PComparerRows.vue'
import PSelectionMenu from '@/components/molecules/PSelectionMenu.vue'
import PAddToPayloads from '@/components/payloads/PAddToPayloads.vue'
import PComparerSlots from './PComparerSlots.vue'
import PComparerSummary from './PComparerSummary.vue'
import { useComparer } from '@/composables/useComparer'
import { DEFAULT_IGNORED } from '@/utils/comparer'

const rows = ref<InstanceType<typeof PComparerRows> | null>(null)

const {
  comparer,
  part,
  bodyOnly,
  pretty,
  ignoreWhitespace,
  collapse,
  ignored,
  reveal,
  openLines,
  cursor,
  ignoredSet,
  choices,
  hiddenHeaders,
  result,
  identical,
  display,
  changes,
  unfold,
  openGap,
  toggleIgnored,
  jump,
} = useComparer((index) => rows.value?.scrollToRow(index))
</script>

<template>
  <div class="p-compare">
    <div class="p-compare__bar">
      <PComparerSlots />

      <PComparerControls
        v-model:part="part"
        v-model:body-only="bodyOnly"
        v-model:pretty="pretty"
        v-model:ignore-whitespace="ignoreWhitespace"
        v-model:collapse="collapse"
        v-model:reveal="reveal"
        :choices="choices"
        :ignored-set="ignoredSet"
        :hidden-headers="hiddenHeaders"
        @toggle-header="toggleIgnored"
        @reset-headers="ignored = [...DEFAULT_IGNORED]"
        @clear-headers="ignored = []"
      >
        <PComparerSummary
          v-if="comparer.left && comparer.right"
          :identical="identical"
          :added="result.added"
          :removed="result.removed"
          :changed="result.changed"
          :changes="changes.length"
          @jump="jump"
        />
      </PComparerControls>
    </div>

    <div v-if="!comparer.left || !comparer.right" class="p-compare__empty">
      <PEmptyTorii
        title="Pick two requests"
        hint="In History, right-click a request and choose Compare, then do the same with a second one. The diff appears here."
      />
    </div>

    <PSelectionMenu v-else>
      <PComparerRows
        ref="rows"
        :display="display"
        :cursor="cursor"
        :reveal="reveal"
        :open-lines="openLines"
        :truncated="result.truncated"
        :hidden-headers="hiddenHeaders"
        @open-gap="openGap"
        @unfold="unfold"
      />

      <template #actions="{ selection }">
        <PAddToPayloads :text="selection.text" />
      </template>
    </PSelectionMenu>
  </div>
</template>

<style scoped>
.p-compare {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.p-compare__bar {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px 12px 16px;
  border-bottom: 1px solid var(--line);
}

.p-compare__empty {
  flex: 1;
  display: flex;
}

.p-compare__empty > * {
  flex: 1;
}
</style>

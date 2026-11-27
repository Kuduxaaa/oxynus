<script setup lang="ts">
/**
 * Signatures view: template catalog and the active signature's YAML source.
 *
 * User signatures are edited in place and saved; built-in signatures are
 * read-only and can be duplicated into an editable user copy. Every draft is
 * validated by the backend, debounced, and only the latest answer is kept.
 */

import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PYamlEditor from '@/components/organisms/PYamlEditor.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PPanelHeader from '@/components/molecules/PPanelHeader.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
import PButton from '@/components/atoms/PButton.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import { useSignatureEditor } from '@/composables/useSignatureEditor'

const {
  templates,
  ui,
  tabs,
  draft,
  status,
  saving,
  duplicating,
  toggling,
  confirmingDelete,
  deleting,
  isUser,
  loadedYaml,
  dirty,
  categories,
  successRate,
  footer,
  save,
  duplicate,
  setEnabled,
  remove,
  select,
} = useSignatureEditor()
</script>

<template>
  <PSecondaryNav title="Signatures" :footer="footer">
    <template #action>
      <PIconButton tooltip="New signature" shortcut="N" @click="ui.open('signature')">
        <PIcon name="plus" :size="14" />
      </PIconButton>
    </template>

    <div v-if="templates.loading && !templates.items.length" class="p-sigs__hint">Loading signatures…</div>

    <div v-for="cat in categories" :key="cat" class="p-sigs__group">
      <div class="label p-sigs__cat">{{ cat }}</div>
      <PNavRow
        v-for="t in templates.grouped[cat]"
        :key="t.id"
        :active="t.id === templates.activeId"
        :label="t.name"
        :sub="t.signature_id"
        @click="select(t.id)"
      >
        <template #leading>
          <span
            class="p-sigs__sev-dot"
            :style="{ background: `var(--sev-${t.severity.toLowerCase()})` }"
          />
        </template>
        <template v-if="!t.is_active" #trailing>
          <span class="p-sigs__off">off</span>
        </template>
      </PNavRow>
    </div>
  </PSecondaryNav>

  <PMainPanel>
    <template v-if="templates.active">
      <PPanelHeader
        :breadcrumb="[
          { label: 'Signatures' },
          { label: templates.active.category },
          { label: templates.active.signature_id },
        ]"
        :title="templates.active.name"
        :tabs="tabs"
        active-tab="source"
      >
        <template #subtitle>
          <span class="p-sigs__subtitle">
            <PSeverityBadge :level="templates.active.severity" variant="dot" />
            <span class="p-sigs__sep">·</span>
            <span class="p-sigs__mono">v{{ templates.active.version }}</span>
            <template v-if="templates.active.author">
              <span class="p-sigs__sep">·</span>
              <span>by {{ templates.active.author }}</span>
            </template>
            <span class="p-sigs__sep">·</span>
            <span>{{ isUser ? 'custom' : 'built-in · read-only' }}</span>
            <span class="p-sigs__sep">·</span>
            <span class="tabular">
              {{ templates.active.execution_count.toLocaleString() }} executions ·
              {{ successRate }}% success
            </span>
          </span>
        </template>

        <template #actions>
          <template v-if="confirmingDelete">
            <PButton variant="ghost" :disabled="deleting" @click="confirmingDelete = false">Cancel</PButton>
            <PButton variant="accent" :disabled="deleting" @click="remove">Delete signature</PButton>
          </template>

          <template v-else>
            <label class="p-sigs__active">
              <PToggle
                :model-value="templates.active.is_active"
                :disabled="toggling"
                @update:model-value="setEnabled"
              />
              <span>Active</span>
            </label>

            <PButton v-if="isUser" variant="ghost" @click="confirmingDelete = true">Delete</PButton>

            <PButton
              :variant="isUser ? 'ghost' : 'primary'"
              :disabled="duplicating || loadedYaml === null"
              @click="duplicate"
            >
              <template #icon><PIcon name="copy" :size="12" /></template>
              Duplicate
            </PButton>

            <PButton
              v-if="isUser"
              variant="primary"
              :disabled="saving || !dirty || status.state === 'invalid'"
              @click="save"
            >
              <template #icon><PIcon name="check" :size="12" /></template>
              {{ saving ? 'Saving…' : 'Save' }}
            </PButton>
          </template>
        </template>
      </PPanelHeader>

      <PYamlEditor v-model="draft" :readonly="!isUser" :status="status" />
    </template>

    <PEmptyTorii
      v-else-if="templates.loaded"
      title="No signatures yet"
      hint="Create a signature to describe a request and the response it should match."
    >
      <template #action>
        <PButton variant="secondary" @click="ui.open('signature')">
          <template #icon><PIcon name="plus" :size="12" /></template>
          New signature
        </PButton>
      </template>
    </PEmptyTorii>
  </PMainPanel>
</template>

<style scoped>
.p-sigs__group {
  margin-bottom: 8px;
}

.p-sigs__cat {
  padding: 6px 8px 4px;
}

.p-sigs__hint {
  padding: 6px 8px;
  font-size: var(--t-sm);
  color: var(--fg-subtle);
}

.p-sigs__sev-dot {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  display: inline-block;
}

.p-sigs__off {
  font-size: 9px;
  color: var(--fg-faint);
  text-transform: uppercase;
  letter-spacing: var(--tracking-label);
}

.p-sigs__subtitle {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.p-sigs__sep {
  color: var(--fg-faint);
}

.p-sigs__mono {
  font-family: var(--font-mono);
}

.p-sigs__active {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-right: 6px;
  font-size: var(--t-sm);
  color: var(--fg-muted);
  cursor: pointer;
}
</style>

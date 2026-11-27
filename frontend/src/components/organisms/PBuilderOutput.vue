<script setup lang="ts">
/**
 * The output step of the visual builder: the extractor and the finding
 * it emits (title template, severity, tags, CVSS), with save actions.
 */

import PBuilderStep from '@/components/molecules/PBuilderStep.vue'
import PEditableList from '@/components/molecules/PEditableList.vue'
import PFormField from '@/components/atoms/PFormField.vue'
import PInput from '@/components/atoms/PInput.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import { SEVERITY_OPTIONS, type VisualBuilder } from '@/composables/useVisualBuilder'

interface Props {
  builder: VisualBuilder
}

const props = defineProps<Props>()

const { extractorName, extractorPatterns, findingTitle, findingSeverity, findingTags, cvss, tagDraft, commitTag, removeTag, outputSummary } = props.builder
</script>

<template>
  <PBuilderStep :step="3" title="Output" :caption="outputSummary" :connector="false">
    <PFormField label="Extractor name" hint="Captured value name. Available later in finding templates as {{name}}.">
      <PInput v-model="extractorName" mono size="sm" placeholder="e.g. error_message" />
    </PFormField>

    <PFormField label="Extractor patterns">
      <PEditableList
        v-model="extractorPatterns"
        kind="regex"
        placeholder="Regex with capture group: (foo[^<]+)"
        add-label="pattern"
      />
    </PFormField>

    <div class="p-vb__divider" />

    <PFormField label="Finding title template">
      <PInput v-model="findingTitle" placeholder="e.g. SQL Injection at {{matched_url}}" />
    </PFormField>

    <div class="p-vb__row">
      <PFormField label="Severity">
        <PSelect v-model="findingSeverity" :options="SEVERITY_OPTIONS" size="sm" />
      </PFormField>
      <PFormField label="Severity preview">
        <div class="p-vb__sev-preview">
          <PSeverityBadge :level="findingSeverity" />
        </div>
      </PFormField>
    </div>

    <PFormField label="Tags">
      <div class="p-vb__tags">
        <span v-for="t in findingTags" :key="t" class="p-vb__tag">
          {{ t }}
          <button type="button" class="p-vb__tag-x" @click="removeTag(t)">
            <PIcon name="close" :size="9" />
          </button>
        </span>
        <form class="p-vb__tag-add" @submit.prevent="commitTag">
          <input v-model="tagDraft" placeholder="Add tag…" class="p-vb__tag-input" />
        </form>
      </div>
    </PFormField>

    <PFormField label="CVSS vector" hint="Optional. Used to score the resulting findings.">
      <PInput v-model="cvss" mono size="sm" placeholder="CVSS:3.1/…" />
    </PFormField>

    <div class="p-vb__footer">
      <PButton variant="ghost">
        <template #icon><PIcon name="play" :size="12" /></template>
        Test against capture
      </PButton>
      <span class="p-vb__spacer" />
      <PButton variant="accent">
        <template #icon><PIcon name="check" :size="12" /></template>
        Save signature
      </PButton>
    </div>
  </PBuilderStep>
</template>

<style scoped>
.p-vb__row {
  display: grid;
  grid-template-columns: 180px 1fr;
  gap: 16px;
  align-items: start;
}

.p-vb__row--method {
  grid-template-columns: 140px 1fr;
}


.p-vb__divider {
  height: 1px;
  background: var(--line);
  margin: 4px -16px;
}

.p-vb__sev-preview {
  display: flex;
  align-items: center;
  height: 28px;
}

.p-vb__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.p-vb__tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 4px 3px 8px;
  font-size: 10.5px;
  font-family: var(--font-mono);
  color: var(--fg-muted);
  background: var(--bg-sunken);
  border: 1px solid var(--line-soft);
  border-radius: var(--r-1);
}

.p-vb__tag-x {
  display: inline-flex;
  color: var(--fg-faint);
  border-radius: var(--r-1);
  padding: 1px;
}

.p-vb__tag-x:hover {
  color: var(--err);
  background: var(--hover);
}

.p-vb__tag-add {
  display: inline-flex;
}

.p-vb__tag-input {
  background: transparent;
  border: 1px dashed var(--line);
  border-radius: var(--r-1);
  padding: 3px 8px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--fg);
  outline: none;
  width: 110px;
}

.p-vb__tag-input:focus {
  border-color: var(--accent);
  border-style: solid;
}

.p-vb__tag-input::placeholder {
  color: var(--fg-faint);
}

.p-vb__footer {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-top: 6px;
  border-top: 1px solid var(--line);
  margin-top: 4px;
}

.p-vb__spacer {
  flex: 1;
}
</style>

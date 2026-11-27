<script setup lang="ts">
/**
 * Visual signature builder — vertical, three-step composition.
 *
 *   1. Request   — method, URL, attack mode, payloads, headers
 *   2. Matchers  — list of matcher cards combined with AND / OR
 *   3. Output    — extractor + finding emit (title, severity, tags)
 *
 * All controls are real (selects, inputs, editable lists). Local state is
 * scoped to the builder; saving back to a real signature is left to a
 * downstream "Save" handler.
 */

import PBuilderMatchers from './PBuilderMatchers.vue'
import PBuilderOutput from './PBuilderOutput.vue'
import PBuilderRequest from './PBuilderRequest.vue'
import { useVisualBuilder } from '@/composables/useVisualBuilder'
import type { SignatureTemplate } from '@/types'

interface Props {
  template: SignatureTemplate
}

const props = defineProps<Props>()

const builder = useVisualBuilder(() => props.template.severity)
</script>

<template>
  <div class="p-vb">
    <div class="p-vb__inner">
      <PBuilderRequest :builder="builder" />
      <PBuilderMatchers :builder="builder" />
      <PBuilderOutput :builder="builder" />
    </div>
  </div>
</template>

<style scoped>

</style>

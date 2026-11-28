<script setup lang="ts">
/**
 * Quick start console beside the hero: the real commands from the README,
 * one tab per way of running Phantom, with a copy action.
 */

import { computed, ref } from 'vue'

import { quickStart } from '../data/quickStart'

const active = ref<number>(0)
const copied = ref<boolean>(false)

const current = computed(() => quickStart[active.value])

/**
 * Copy the active tab's commands, without the prompt or comment lines.
 * The prompt is a CSS pseudo-element, so it is never part of the text.
 */
async function copy(): Promise<void> {
  const text = current.value.lines
    .filter((line) => line.kind !== 'note')
    .map((line) => line.text)
    .join('\n')

  try {
    await navigator.clipboard.writeText(text)
    copied.value = true
    window.setTimeout(() => (copied.value = false), 1400)
  } catch {
    copied.value = false
  }
}
</script>

<template>
  <section class="kuro-console" aria-label="Quick start">
    <header class="kuro-console__bar">
      <div class="kuro-console__tabs" role="tablist">
        <button
          v-for="(tab, index) in quickStart"
          :key="tab.label"
          type="button"
          role="tab"
          class="kuro-console__tab"
          :class="{ 'is-active': index === active }"
          :aria-selected="index === active"
          @click="active = index"
        >
          {{ tab.label }}
        </button>
      </div>

      <button type="button" class="kuro-console__copy" @click="copy">
        {{ copied ? 'Copied' : 'Copy' }}
      </button>
    </header>

    <pre class="kuro-console__body" role="tabpanel"><code><span
      v-for="(line, index) in current.lines"
      :key="index"
      class="kuro-console__line"
      :class="`is-${line.kind}`"
    >{{ line.text }}
</span></code></pre>

    <footer class="kuro-console__foot">
      <span class="kuro-console__dot" aria-hidden="true" />
      {{ current.note }}
    </footer>
  </section>
</template>

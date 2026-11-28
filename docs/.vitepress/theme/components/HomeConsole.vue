<script setup lang="ts">
/**
 * Quick start console beside the hero: the real commands from the README,
 * one tab per way of running Phantom, with a copy action. Notes and
 * comment lines follow the page's language; commands never change.
 */

import { computed, ref } from 'vue'

import { quickStart } from '../data/quickStart'
import { useKuro } from '../i18n'

const { strings } = useKuro()

const active = ref<number>(0)
const copied = ref<boolean>(false)

const current = computed(() => quickStart[active.value])

const note = computed(() => strings.value.console.notes[current.value.label] ?? current.value.note)

/**
 * A console line as shown: comment lines in the page's language.
 *
 * @param text Line text from the quick start data.
 */
function shown(text: string): string {
  return strings.value.console.comments[text] ?? text
}

/**
 * Copy the active tab's commands, without the comment lines.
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
  <section class="kuro-console" :aria-label="strings.console.label">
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
        {{ copied ? strings.console.copied : strings.console.copy }}
      </button>
    </header>

    <pre class="kuro-console__body" role="tabpanel"><code><span
      v-for="(line, index) in current.lines"
      :key="index"
      class="kuro-console__line"
      :class="`is-${line.kind}`"
    >{{ shown(line.text) }}
</span></code></pre>

    <footer class="kuro-console__foot">
      <span class="kuro-console__dot" aria-hidden="true" />
      {{ note }}
    </footer>
  </section>
</template>

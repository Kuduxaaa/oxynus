<script setup lang="ts">
/**
 * Quiet actions above the doc footer: open this page as Markdown, copy it
 * as Markdown, or open llms.txt. The Markdown copies are written next to
 * the HTML at build time; llms.txt is the one of the page's language.
 */

import { computed, ref } from 'vue'
import { useData, withBase } from 'vitepress'

import { useKuro } from '../i18n'

const { page }    = useData()
const { strings } = useKuro()

const state = ref<'idle' | 'copied' | 'failed'>('idle')

const markdownUrl = computed(() => withBase(`/${page.value.relativePath}`))

/**
 * Fetch this page's Markdown and put it on the clipboard.
 */
async function copyPage(): Promise<void> {
  try {
    const response = await fetch(markdownUrl.value)

    if (!response.ok) {
      throw new Error(String(response.status))
    }

    await navigator.clipboard.writeText(await response.text())
    state.value = 'copied'
  } catch {
    state.value = 'failed'
  }

  window.setTimeout(() => (state.value = 'idle'), 1800)
}

const copyLabel = computed(() => {
  const labels = strings.value.pageMd

  return { idle: labels.copy, copied: labels.copied, failed: labels.failed }[state.value]
})
</script>

<template>
  <nav v-if="page.relativePath" class="kuro-pagemd" :aria-label="strings.pageMd.label">
    <a class="kuro-pagemd__action" :href="markdownUrl" target="_blank" rel="noreferrer">
      <span class="kuro-pagemd__glyph" aria-hidden="true">MD</span>
      {{ strings.pageMd.view }}
    </a>

    <button type="button" class="kuro-pagemd__action" @click="copyPage">
      {{ copyLabel }}
    </button>

    <a class="kuro-pagemd__action is-quiet" :href="withBase(strings.pageMd.llms)" target="_blank" rel="noreferrer">llms.txt</a>
  </nav>
</template>

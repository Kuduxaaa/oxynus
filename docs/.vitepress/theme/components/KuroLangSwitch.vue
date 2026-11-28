<script setup lang="ts">
/**
 * Language switch in the navbar, in place of the default theme's globe
 * menu: a small segmented control with one mono code per language. The
 * current language is pressed; another language opens the same page in
 * it, or its nearest translated page, which the title explains.
 */

import { withBase } from 'vitepress'

import { useLangs } from '../composables/langs'
import { useKuro } from '../i18n'

const { allLinks } = useLangs({ correspondingLink: true })
const { strings }  = useKuro()

/**
 * Two-letter code shown for a language: `ru-RU` → `RU`.
 *
 * @param lang BCP 47 language tag.
 */
function code(lang: string): string {
  return lang.slice(0, 2).toUpperCase()
}
</script>

<template>
  <nav v-if="allLinks.length > 1" class="kuro-lang" :aria-label="strings.lang.label">
    <a
      v-for="locale in allLinks"
      :key="locale.lang"
      class="kuro-lang__option"
      :class="{ 'is-current': locale.current }"
      :href="withBase(locale.link)"
      :hreflang="locale.lang"
      :lang="locale.lang"
      :aria-current="locale.current ? 'true' : undefined"
      :aria-label="locale.text"
      :title="locale.current || locale.exact ? locale.text : `${locale.text} · ${strings.lang.untranslated}`"
    >{{ code(locale.lang) }}</a>
  </nav>
</template>

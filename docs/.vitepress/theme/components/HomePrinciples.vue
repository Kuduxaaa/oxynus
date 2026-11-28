<script setup lang="ts">
/**
 * The engineering principles strip from the home page frontmatter, with
 * links to where to read next, in the page's language where a
 * translation exists.
 */

import { computed } from 'vue'
import { useData, withBase } from 'vitepress'

import { useKuro } from '../i18n'

interface Principle {
  title : string
  body  : string
}

const { frontmatter }   = useData()
const { strings, link } = useKuro()

const principles = computed<Principle[]>(() => frontmatter.value.principles ?? [])

const next = computed(() => strings.value.principles.next.map((item) => ({ ...item, link: link(item.link) })))
</script>

<template>
  <section v-if="principles.length" class="kuro-section" aria-labelledby="kuro-principles">
    <div class="kuro-section__inner">
      <header class="kuro-section__head">
        <p class="kuro-eyebrow">{{ strings.principles.eyebrow }}</p>
        <h2 id="kuro-principles" class="kuro-section__title">{{ strings.principles.title }}</h2>
      </header>

      <div class="kuro-principles">
        <article v-for="principle in principles" :key="principle.title" class="kuro-principle">
          <h3 class="kuro-principle__title">{{ principle.title }}</h3>
          <p class="kuro-principle__body">{{ principle.body }}</p>
        </article>
      </div>

      <nav class="kuro-next" :aria-label="strings.principles.readNext">
        <a v-for="item in next" :key="item.link" class="kuro-next__link" :href="withBase(item.link)">
          {{ item.label }}
          <span class="kuro-next__arrow" aria-hidden="true">→</span>
        </a>
      </nav>
    </div>
  </section>
</template>

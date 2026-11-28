<script setup lang="ts">
/**
 * The engineering principles strip from the home page frontmatter, with
 * links to where to read next.
 */

import { computed } from 'vue'
import { useData, withBase } from 'vitepress'

interface Principle {
  title : string
  body  : string
}

const { frontmatter } = useData()

const principles = computed<Principle[]>(() => frontmatter.value.principles ?? [])

const next = [
  { label: 'Status and limitations', link: '/roadmap/status' },
  { label: 'Verification log',       link: '/roadmap/verification-log' },
  { label: 'Data models',            link: '/reference/models/' },
]
</script>

<template>
  <section v-if="principles.length" class="kuro-section" aria-labelledby="kuro-principles">
    <div class="kuro-section__inner">
      <header class="kuro-section__head">
        <p class="kuro-eyebrow">Principles</p>
        <h2 id="kuro-principles" class="kuro-section__title">The backend is the source of truth</h2>
      </header>

      <div class="kuro-principles">
        <article v-for="principle in principles" :key="principle.title" class="kuro-principle">
          <h3 class="kuro-principle__title">{{ principle.title }}</h3>
          <p class="kuro-principle__body">{{ principle.body }}</p>
        </article>
      </div>

      <nav class="kuro-next" aria-label="Read next">
        <a v-for="item in next" :key="item.link" class="kuro-next__link" :href="withBase(item.link)">
          {{ item.label }}
          <span class="kuro-next__arrow" aria-hidden="true">→</span>
        </a>
      </nav>
    </div>
  </section>
</template>

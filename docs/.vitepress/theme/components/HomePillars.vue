<script setup lang="ts">
/**
 * The product pillars from the home page frontmatter, each with an honest
 * status: available, or partial with a short note on what is missing.
 * The frontmatter of each language's home page carries its own text.
 */

import { computed } from 'vue'
import { useData, withBase } from 'vitepress'

import { useKuro } from '../i18n'

interface Pillar {
  title  : string
  body   : string
  link   : string
  status : 'available' | 'partial'
  note?  : string
}

const { frontmatter } = useData()
const { strings }     = useKuro()

const pillars = computed<Pillar[]>(() => frontmatter.value.pillars ?? [])

/**
 * Status label shown on a pillar card.
 *
 * @param pillar Pillar from frontmatter.
 */
function statusLabel(pillar: Pillar): string {
  return pillar.status === 'available' ? strings.value.pillars.available : (pillar.note ?? strings.value.pillars.inProgress)
}
</script>

<template>
  <section v-if="pillars.length" class="kuro-section" aria-labelledby="kuro-pillars">
    <div class="kuro-section__inner">
      <header class="kuro-section__head">
        <p class="kuro-eyebrow">{{ strings.pillars.eyebrow }}</p>
        <h2 id="kuro-pillars" class="kuro-section__title">{{ strings.pillars.title }}</h2>
      </header>

      <div class="kuro-pillars">
        <a
          v-for="(pillar, index) in pillars"
          :key="pillar.title"
          class="kuro-pillar"
          :href="withBase(pillar.link)"
        >
          <span class="kuro-pillar__index">{{ String(index + 1).padStart(2, '0') }}</span>

          <h3 class="kuro-pillar__title">{{ pillar.title }}</h3>

          <p class="kuro-pillar__body">{{ pillar.body }}</p>

          <span class="kuro-status" :class="`is-${pillar.status}`">
            <span class="kuro-status__dot" aria-hidden="true" />
            {{ statusLabel(pillar) }}
          </span>
        </a>
      </div>
    </div>
  </section>
</template>

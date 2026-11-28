<script setup lang="ts">
/**
 * A Connections section that is planned but not built: says so plainly,
 * with what it will do, instead of showing controls that do nothing.
 */

import './connections.css'

interface Props {
  title: string
  text:  string
}

defineProps<Props>()
</script>

<template>
  <div class="p-conn-page">
    <header class="p-conn-head">
      <div>
        <h2>{{ title }}</h2>
        <p>Coming in a later phase of the Agent Bridge.</p>
      </div>
    </header>

    <div class="p-conn-empty">
      <strong>Not available yet</strong>
      <span>{{ text }}</span>
    </div>
  </div>
</template>

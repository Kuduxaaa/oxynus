<script setup lang="ts">
/**
 * The rules no grant can override, as the backend lists them, and what
 * the grants decide instead. Shown under the permissions editor.
 */

import PIcon from '@/components/atoms/PIcon.vue'
import { useConnectionsStore } from '@/stores/connections'
import './ai.css'

const connections = useConnectionsStore()
</script>

<template>
  <section class="p-conn-card p-ai-rules" aria-labelledby="p-ai-rules">
    <header>
      <PIcon name="shield" :size="16" />
      <div>
        <h3 id="p-ai-rules">Never allowed, whatever the grants</h3>
        <p>So an agent can never widen its own access or reach outside this workstation. Everything else follows the grants: Full access includes changing a vault's scope, creating and deleting vaults, deleting history, unmasked secrets, and finalising and exporting reports.</p>
      </div>
    </header>

    <ul>
      <li v-for="rule in connections.model?.hard_rules ?? []" :key="rule">{{ rule }}</li>
    </ul>
  </section>
</template>

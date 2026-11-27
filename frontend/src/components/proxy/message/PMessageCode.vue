<script setup lang="ts">
/**
 * Read-only code view of the message viewer: highlighted tokens, or plain
 * text when `tokens` is not given (the hex dump). Scrolls on its own and
 * wraps long lines when `wrap` is on.
 */

import type { TextPiece } from '@/utils/secrets'

interface Props {
  wrap:    boolean
  tokens?: TextPiece[] | null
  text?:   string
}

withDefaults(defineProps<Props>(), {
  tokens: null,
  text:   '',
})
</script>

<template>
  <pre v-if="tokens" class="p-message__code p-message__scroll" :class="{ 'is-wrapped': wrap }"><span
    v-for="(token, index) in tokens"
    :key="index"
    :class="token.cls"
  >{{ token.text }}</span></pre>

  <pre v-else class="p-message__code p-message__scroll" :class="{ 'is-wrapped': wrap }">{{ text }}</pre>
</template>

<style scoped>
.p-message__code {
  margin: 0;
  padding: 12px 14px 16px;
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.7;
  color: var(--fg-muted);
  tab-size: 2;
  white-space: pre;
}

.p-message__code.is-wrapped {
  white-space: pre-wrap;
  word-break: break-all;
}

.p-message__scroll {
  flex: 1;
  min-height: 0;
  overflow: auto;
}
</style>

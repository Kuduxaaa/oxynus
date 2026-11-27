<script setup lang="ts">
/**
 * Request card of the Repeater: the raw HTTP editor bound with `v-model`
 * and a footer with the parse error, the load note or a hint. Ctrl/⌘+Enter
 * anywhere in the card emits `send`.
 */

import PMessageView from '@/components/proxy/message/PMessageView.vue'

interface Props {
  error: string | null
  note:  string | null
}

defineProps<Props>()

const raw = defineModel<string>({ required: true })

const emit = defineEmits<{ send: [] }>()
</script>

<template>
  <section @keydown.ctrl.enter.prevent="emit('send')" @keydown.meta.enter.prevent="emit('send')">
    <PMessageView v-model="raw" editable label="Request" />

    <footer class="p-repeater__foot" :class="{ 'is-err': error }">
      {{ error ?? note ?? 'Edit the request and press Ctrl ↵ to send' }}
    </footer>
  </section>
</template>

<style scoped>
.p-repeater__foot {
  padding: 8px 14px;
  border-top: 1px solid var(--line-soft);
  font-size: 12px;
  color: var(--fg-faint);
}

.p-repeater__foot.is-err {
  color: var(--err);
}
</style>

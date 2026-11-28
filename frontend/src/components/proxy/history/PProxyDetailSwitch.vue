<script setup lang="ts">
/**
 * Segmented switch of the exchange detail: Request, Response (with its
 * status), Cookies (when there are any) and Messages for a WebSocket
 * session, plus the Split toggle that shows request and response
 * together. `together` says both are on screen, so both segments read
 * as active; `splittable` is off below the table, where request and
 * response sit side by side whenever they fit.
 */

import { computed } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'

type View = 'request' | 'response' | 'cookies' | 'messages'

interface Props {
  active:      View
  together:    boolean
  splittable?: boolean
  status:      number
  cookies:     number
  messages:    number | null
}

const props = withDefaults(defineProps<Props>(), {
  splittable: true,
})

const view = defineModel<View>('view', { required: true })
const split = defineModel<boolean>('split', { required: true })

const statusClass = computed<string>(() => `tok-status-${String(props.status)[0] ?? '0'}`)
</script>

<template>
  <div class="p-detail__switch">
    <div class="p-detail__segments" role="tablist" aria-label="Exchange part">
      <button
        type="button"
        role="tab"
        class="p-detail__segment"
        :class="{ 'is-active': active === 'request' || together }"
        :aria-selected="active === 'request'"
        @click="view = 'request'"
      >
        Request
      </button>

      <button
        type="button"
        role="tab"
        class="p-detail__segment"
        :class="{ 'is-active': active === 'response' || together }"
        :aria-selected="active === 'response'"
        @click="view = 'response'"
      >
        Response
        <span v-if="status" class="tok-status" :class="statusClass">{{ status }}</span>
      </button>

      <button
        v-if="cookies"
        type="button"
        role="tab"
        class="p-detail__segment"
        :class="{ 'is-active': active === 'cookies' }"
        :aria-selected="active === 'cookies'"
        @click="view = 'cookies'"
      >
        Cookies <em>{{ cookies }}</em>
      </button>

      <button
        v-if="messages !== null"
        type="button"
        role="tab"
        class="p-detail__segment"
        :class="{ 'is-active': active === 'messages' }"
        :aria-selected="active === 'messages'"
        @click="view = 'messages'"
      >
        Messages <em>{{ messages.toLocaleString() }}</em>
      </button>
    </div>

    <button
      v-if="splittable"
      type="button"
      class="p-detail__layout"
      :class="{ 'is-on': split }"
      :aria-pressed="split"
      :title="split ? 'Show one at a time' : 'Show request and response together'"
      @click="split = !split"
    >
      <PIcon name="sidebar" :size="14" />
      Split
    </button>
  </div>
</template>

<style scoped>
.p-detail__switch {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 12px 12px 18px;
}

.p-detail__segments {
  display: flex;
  gap: 2px;
  padding: 3px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-detail__segment {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 12px;
  border-radius: 7px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg-subtle);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease);
}

.p-detail__segment:hover {
  color: var(--fg-muted);
}

.p-detail__segment.is-active {
  color: var(--fg);
  background: var(--surface-3);
  box-shadow:
    0 0 0 1px var(--line-strong),
    0 1px 2px rgba(0, 0, 0, 0.4);
}

.p-detail__segment .tok-status {
  font-family: var(--font-mono);
  font-size: 11px;
}

.p-detail__segment em {
  font-style: normal;
  font-size: 11px;
  color: var(--fg-faint);
}

.p-detail__layout {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px;
  margin-left: auto;
  border-radius: var(--r-2);
  font-size: 12px;
  color: var(--fg-faint);
  transition:
    color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}

.p-detail__layout:hover {
  color: var(--fg-muted);
  background: var(--hover);
}

.p-detail__layout.is-on {
  color: var(--fg);
  background: var(--active);
}
</style>

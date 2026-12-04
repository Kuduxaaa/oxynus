<script setup lang="ts">
/**
 * Single line in the live scan terminal — timestamp, level, body.
 *
 * Accepts backend log lines (`ts` in epoch seconds) as well as preformatted
 * lines. Finding lines carry their severity as a `[high]` prefix; that
 * severity drives the level label and the subtle severity-tinted leading
 * gradient, so matches stand out without "hacker glow".
 */
import { computed } from 'vue'
import type { ScanLineLevel } from '@/types'
import { maskText } from '@/utils/secrets'

export interface ScanLineInput {
  ts: number | string
  level: ScanLineLevel
  text: string
}

interface Props {
  line: ScanLineInput
}

const props = defineProps<Props>()

const SEVERITIES = ['critical', 'high', 'medium', 'low', 'info'] as const

type LineSeverity = (typeof SEVERITIES)[number]

const PREFIX = /^\[(critical|high|medium|low|info)\]\s*/i

/**
 * Severity of a finding line, read from its `[severity]` prefix.
 */
const severity = computed<LineSeverity | null>(() => {
  if (SEVERITIES.includes(props.line.level as LineSeverity)) {
    return props.line.level as LineSeverity
  }

  if (props.line.level !== 'finding') {
    return null
  }

  const match = PREFIX.exec(props.line.text)

  return match ? (match[1]!.toLowerCase() as LineSeverity) : 'info'
})

const isMatch = computed<boolean>(() => severity.value !== null)

const label = computed<string>(() => {
  if (severity.value) {
    return severity.value
  }

  return props.line.level === 'info' ? '·' : props.line.level
})

const body = computed<string>(() =>
  props.line.level === 'finding' ? props.line.text.replace(PREFIX, '') : props.line.text,
)

const timestamp = computed<string>(() => {
  if (typeof props.line.ts === 'string') {
    return props.line.ts
  }

  return new Date(props.line.ts * 1000).toLocaleTimeString('en-GB', { hour12: false })
})

const levelColor = computed<string>(() => {
  if (severity.value) {
    return `var(--sev-${severity.value})`
  }

  if (props.line.level === 'warn') {
    return 'var(--warn)'
  }

  if (props.line.level === 'error') {
    return 'var(--err)'
  }

  return 'var(--fg-muted)'
})

const rowBackground = computed<string>(() => {
  if (!severity.value) {
    return 'transparent'
  }

  return `linear-gradient(90deg, var(--sev-${severity.value}-bg), transparent 240px)`
})
</script>

<template>
  <div class="p-scan-line" :style="{ background: rowBackground }">
    <span class="p-scan-line__ts">{{ timestamp }}</span>

    <span class="p-scan-line__level" :style="{ color: levelColor }">
      {{ label }}
    </span>

    <span
      class="p-scan-line__text"
      :class="{ 'is-match': isMatch, 'is-error': line.level === 'error' }"
    >{{ maskText(body) }}</span>
  </div>
</template>

<style scoped>
.p-scan-line {
  display: grid;
  grid-template-columns: 90px 60px 1fr;
  padding: 1px 20px;
  align-items: baseline;
}

.p-scan-line__ts {
  color: var(--fg-faint);
  font-size: 11px;
}

.p-scan-line__level {
  font-size: 9px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: var(--tracking-label);
}

.p-scan-line__text {
  color: var(--fg-muted);
  word-break: break-word;
}

.p-scan-line__text.is-match {
  color: var(--fg);
}

.p-scan-line__text.is-error {
  color: var(--err);
}

@media (max-width: 639.98px) {
  .p-scan-line {
    display: flex;
    flex-wrap: wrap;
    column-gap: 10px;
    padding: 4px 12px;
  }

  .p-scan-line__text {
    flex-basis: 100%;
  }
}
</style>

/**
 * State of the visual signature builder: the request (method, path,
 * attack mode, payloads, headers), the matchers and how they combine, and
 * the output (extractor and the finding it emits), with one-line
 * summaries for each step. Local to the builder until it is saved.
 */

import { computed, ref, watch } from 'vue'
import type { Severity } from '@/types'

export type MatcherType = 'word' | 'regex' | 'status' | 'size'
export type MatcherPart = 'body' | 'headers' | 'all'
export type MatcherCondition = 'and' | 'or'

export interface Matcher {
  id: number
  type: MatcherType
  title: string
  patterns: string[]
  negative: boolean
  part: MatcherPart
  condition: MatcherCondition
}

export const METHOD_OPTIONS = [
  { value: 'GET', label: 'GET' },
  { value: 'POST', label: 'POST' },
  { value: 'PUT', label: 'PUT' },
  { value: 'DELETE', label: 'DELETE' },
  { value: 'PATCH', label: 'PATCH' },
]

export const ATTACK_OPTIONS = [
  { value: 'batteringram', label: 'Batteringram (single payload set)' },
  { value: 'pitchfork', label: 'Pitchfork (parallel sets)' },
  { value: 'clusterbomb', label: 'Clusterbomb (cartesian product)' },
]

export const TYPE_OPTIONS: Array<{ value: MatcherType; label: string }> = [
  { value: 'word', label: 'Word match' },
  { value: 'regex', label: 'Regex' },
  { value: 'status', label: 'Status code' },
  { value: 'size', label: 'Body size' },
]

export const PART_OPTIONS: Array<{ value: MatcherPart; label: string }> = [
  { value: 'body', label: 'Response body' },
  { value: 'headers', label: 'Response headers' },
  { value: 'all', label: 'All' },
]

export const SEVERITY_OPTIONS = [
  { value: 'critical', label: 'Critical' },
  { value: 'high', label: 'High' },
  { value: 'medium', label: 'Medium' },
  { value: 'low', label: 'Low' },
  { value: 'info', label: 'Info' },
]

/**
 * Builder state, following the signature's severity.
 */
export function useVisualBuilder(severity: () => Lowercase<Severity>) {
  const reqMethod = ref<string>('GET')
  const urlPath = ref<string>('{{BaseURL}}/?id=1{{payload}}')
  const attack = ref<string>('batteringram')
  const payloads = ref<string[]>(["' OR 1=1--", "1' AND SLEEP(5)--", '1" UNION SELECT NULL--'])
  const headers = ref<Array<{ key: string; value: string }>>([
    { key: 'User-Agent', value: 'Phantom/1.0' },
    { key: 'Accept', value: '*/*' },
  ])
  const stopAtFirst = ref<boolean>(true)

  const logic = ref<'and' | 'or'>('and')
  const matchers = ref<Matcher[]>([
    {
      id: 1,
      type: 'word',
      title: 'Reject Adminer pages',
      patterns: ['Adminer'],
      negative: true,
      part: 'body',
      condition: 'and',
    },
    {
      id: 2,
      type: 'regex',
      title: 'SQL error patterns',
      patterns: ['SQL syntax.*MySQL', 'Warning.*mysqli?', 'PostgreSQL.*ERROR', 'ORA-[0-9]{5}'],
      negative: false,
      part: 'body',
      condition: 'or',
    },
  ])

  const extractorName = ref<string>('error_message')
  const extractorPatterns = ref<string[]>(['(SQL syntax[^<]+)', '(PostgreSQL ERROR[^<]+)'])

  const findingTitle = ref<string>('SQL Injection at {{matched_url}}')
  const findingSeverity = ref<Lowercase<Severity>>('critical')
  const findingTags = ref<string[]>(['sqli', 'injection', 'owasp-a03', 'cwe-89'])
  const cvss = ref<string>('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H')

  watch(
    severity,
    (v) => {
      findingSeverity.value = v
    },
    { immediate: true },
  )

  const tagDraft = ref<string>('')

  function addHeader(): void {
    headers.value.push({ key: '', value: '' })
  }

  function removeHeader(idx: number): void {
    headers.value.splice(idx, 1)
  }

  function addMatcher(): void {
    const id = Math.max(0, ...matchers.value.map((m) => m.id)) + 1
    matchers.value.push({
      id,
      type: 'regex',
      title: 'New matcher',
      patterns: [],
      negative: false,
      part: 'body',
      condition: 'or',
    })
  }

  function removeMatcher(id: number): void {
    matchers.value = matchers.value.filter((m) => m.id !== id)
  }

  function commitTag(): void {
    const v = tagDraft.value.trim()
    if (!v || findingTags.value.includes(v)) return
    findingTags.value = [...findingTags.value, v]
    tagDraft.value = ''
  }

  function removeTag(tag: string): void {
    findingTags.value = findingTags.value.filter((t) => t !== tag)
  }

  const requestSummary = computed<string>(
    () => `${reqMethod.value} ${urlPath.value.length > 50 ? urlPath.value.slice(0, 47) + '…' : urlPath.value}`,
  )

  const matcherSummary = computed<string>(
    () => `${matchers.value.length} matcher${matchers.value.length === 1 ? '' : 's'} combined with ${logic.value.toUpperCase()}`,
  )

  const outputSummary = computed<string>(
    () => `Emit ${findingSeverity.value} finding · ${findingTags.value.length} tag${findingTags.value.length === 1 ? '' : 's'}`,
  )

  return {
    reqMethod,
    urlPath,
    attack,
    payloads,
    headers,
    stopAtFirst,
    logic,
    matchers,
    extractorName,
    extractorPatterns,
    findingTitle,
    findingSeverity,
    findingTags,
    cvss,
    tagDraft,
    addHeader,
    removeHeader,
    addMatcher,
    removeMatcher,
    commitTag,
    removeTag,
    requestSummary,
    matcherSummary,
    outputSummary,
  }
}

export type VisualBuilder = ReturnType<typeof useVisualBuilder>

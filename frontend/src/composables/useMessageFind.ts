/**
 * Find in message: the query and options, matches over the shown lines,
 * the current match, and next / previous. Matches are grouped by line for
 * rendering. The search always runs on what the view shows, so masked
 * secrets cannot be found.
 *
 * An agent's highlight (`agent`, `docs/agents/ui-control.md`) uses the
 * same marks while find is closed, and is cleared with `clearAgent`.
 */

import { computed, ref, watch, type Ref } from 'vue'
import { compileFind, findMatches, type FindMatch } from '@/utils/viewer/find'
import type { CodeLine } from '@/utils/viewer/lines'

export function useMessageFind(lines: Ref<CodeLine[]>) {
  const open = ref<boolean>(false)
  const query = ref<string>('')
  const caseSensitive = ref<boolean>(false)
  const regex = ref<boolean>(false)
  const current = ref<number>(0)
  const agent = ref<FindMatch[]>([])

  const compiled = computed(() => compileFind(query.value, { caseSensitive: caseSensitive.value, regex: regex.value }))

  const error = computed<string | null>(() => (compiled.value && 'error' in compiled.value ? compiled.value.error : null))

  const matches = computed<FindMatch[]>(() => {
    if (!open.value) {
      return agent.value
    }

    return compiled.value && 'pattern' in compiled.value ? findMatches(lines.value, compiled.value.pattern) : []
  })

  const byLine = computed<Map<number, FindMatch[]>>(() => {
    const map = new Map<number, FindMatch[]>()

    for (const match of matches.value) {
      const list = map.get(match.line)

      if (list) {
        list.push(match)
      } else {
        map.set(match.line, [match])
      }
    }

    return map
  })

  const active = computed<FindMatch | null>(() => matches.value[current.value] ?? null)

  watch(matches, () => {
    current.value = 0
  })

  function step(delta: number): void {
    const count = matches.value.length

    if (count) {
      current.value = (current.value + delta + count) % count
    }
  }

  function close(): void {
    open.value = false
  }

  function clearAgent(): void {
    agent.value = []
  }

  return { open, query, caseSensitive, regex, current, error, agent, matches, byLine, active, next: () => step(1), previous: () => step(-1), close, clearAgent }
}

export type MessageFindState = ReturnType<typeof useMessageFind>

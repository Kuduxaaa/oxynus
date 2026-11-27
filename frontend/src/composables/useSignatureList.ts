/**
 * The signature catalogue as the sidebar shows it: a search over name, id
 * and tags, a filter (all, active, custom) and the matching signatures
 * grouped by category, custom first.
 */

import { computed, ref } from 'vue'
import { useTemplatesStore } from '@/stores/templates'
import type { SignatureTemplate } from '@/types'

export type SignatureFilter = 'all' | 'active' | 'custom'

export interface SignatureGroup {
  category: string
  items:    SignatureTemplate[]
}

/**
 * Whether a signature matches a lower-cased search query.
 */
export function matchesSignature(template: SignatureTemplate, query: string): boolean {
  if (!query) {
    return true
  }

  return (
    template.name.toLowerCase().includes(query) ||
    template.signature_id.toLowerCase().includes(query) ||
    template.tags.some((tag) => tag.toLowerCase().includes(query))
  )
}

export function useSignatureList() {
  const templates = useTemplatesStore()

  const query = ref<string>('')
  const filter = ref<SignatureFilter>('all')

  const counts = computed<Record<SignatureFilter, number>>(() => ({
    all:    templates.items.length,
    active: templates.items.filter((item) => item.is_active).length,
    custom: templates.items.filter((item) => item.source === 'user').length,
  }))

  const groups = computed<SignatureGroup[]>(() => {
    const needle = query.value.trim().toLowerCase()
    const byCategory = new Map<string, SignatureTemplate[]>()

    for (const item of templates.items) {
      if (filter.value === 'active' && !item.is_active) {
        continue
      }

      if (filter.value === 'custom' && item.source !== 'user') {
        continue
      }

      if (!matchesSignature(item, needle)) {
        continue
      }

      const category = item.source === 'user' ? 'custom' : item.category || 'other'

      byCategory.set(category, [...(byCategory.get(category) ?? []), item])
    }

    return [...byCategory.entries()]
      .sort(([a], [b]) => (a === 'custom' ? -1 : b === 'custom' ? 1 : a.localeCompare(b)))
      .map(([category, items]) => ({ category, items: items.sort((a, b) => a.name.localeCompare(b.name)) }))
  })

  const shown = computed<number>(() => groups.value.reduce((sum, group) => sum + group.items.length, 0))

  return { query, filter, counts, groups, shown }
}

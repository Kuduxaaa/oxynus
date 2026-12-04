/**
 * How the model picker names and finds models: the provider's own name
 * when it gives one (else the id), a context window in short form, and a
 * filter that matches the name or the id, every word in any order.
 */

import type { ModelInfo } from '@/api/providerTypes'

/**
 * The model's name as the picker shows it.
 */
export function modelName(model: Pick<ModelInfo, 'id' | 'label'> | null | undefined, fallback: string | null = null): string | null {
  if (!model) {
    return fallback
  }

  return model.label && model.label !== model.id ? model.label : model.id
}

/**
 * A context window as "8K", "512K" or "1M" tokens.
 */
export function contextSize(tokens: number | null | undefined): string | null {
  if (!tokens || tokens <= 0) {
    return null
  }

  if (tokens >= 1_000_000) {
    const millions = tokens / 1_000_000

    return `${Number.isInteger(millions) ? millions : millions.toFixed(1)}M`
  }

  return `${Math.round(tokens / 1000)}K`
}

/**
 * The models whose name or id contains every word of the query.
 */
export function filterModels<T extends Pick<ModelInfo, 'id' | 'label'>>(models: T[], query: string): T[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)

  if (!words.length) {
    return models
  }

  return models.filter((model) => {
    const haystack = `${model.label} ${model.id}`.toLowerCase()

    return words.every((word) => haystack.includes(word))
  })
}

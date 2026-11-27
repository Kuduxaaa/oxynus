/**
 * Pure helpers of the new-scan form.
 */

import type { Target } from '@/types'

/**
 * Default start URL for a target.
 */
export function defaultUrl(t: Target | undefined): string {
  return t ? `https://${t.identifier}/` : ''
}

/**
 * Add or remove a value from a list.
 */
export function toggle<T>(list: T[], value: T): T[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value]
}

/**
 * Parse "Name: value" lines into a header map.
 */
export function parseHeaders(text: string): Record<string, string> {
  const result: Record<string, string> = {}

  for (const line of text.split('\n')) {
    const index = line.indexOf(':')

    if (index <= 0) {
      continue
    }

    const name = line.slice(0, index).trim()
    const value = line.slice(index + 1).trim()

    if (name) {
      result[name] = value
    }
  }

  return result
}

/**
 * An integer from form text, or the fallback.
 */
export function toInt(value: string, fallback: number): number {
  const parsed = Number.parseInt(value, 10)

  return Number.isFinite(parsed) ? parsed : fallback
}

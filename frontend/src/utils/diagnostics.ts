/**
 * Facts of a diagnostic check in words: sizes in bytes as sizes, flags
 * as yes or no, empty values left out.
 */

import { t } from '@/i18n'
import { formatBytes } from '@/utils/format'

const BYTES = new Set(['free_bytes', 'total_bytes'])

/**
 * One fact as `label value`, or null when it says nothing.
 */
export function factText(key: string, value: string | number | boolean | null): string | null {
  if (value === null || value === '') {
    return null
  }

  const label = key.replace(/_bytes$/, '').replace(/_/g, ' ')

  if (BYTES.has(key) && typeof value === 'number') {
    return `${label} ${formatBytes(value)}`
  }

  if (typeof value === 'boolean') {
    return `${label} ${value ? t('settings.diagnostics.yes') : t('settings.diagnostics.no')}`
  }

  return `${label} ${value}`
}

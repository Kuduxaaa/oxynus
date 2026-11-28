/**
 * The tag palette, matching the backend `TagColor` enum. Each colour is a
 * theme token (`--tag-<name>` in tokens-dark-code.css and
 * tokens-light-code.css): a softened tone on the Kuro ground, an ink tone
 * on paper. Chips use it for the dot and text, with a faint tinted fill.
 * `hex` keeps its name for callers but holds that CSS colour.
 */

import type { TagColor } from '@/api/annotationTypes'
import { t } from '@/i18n'

export const TAG_COLORS: { value: TagColor; label: string; hex: string }[] = [
  { value: 'gray',   get label() { return t('menus.colours.gray') },   hex: 'var(--tag-gray)' },
  { value: 'red',    get label() { return t('menus.colours.red') },    hex: 'var(--tag-red)' },
  { value: 'orange', get label() { return t('menus.colours.orange') }, hex: 'var(--tag-orange)' },
  { value: 'amber',  get label() { return t('menus.colours.amber') },  hex: 'var(--tag-amber)' },
  { value: 'green',  get label() { return t('menus.colours.green') },  hex: 'var(--tag-green)' },
  { value: 'teal',   get label() { return t('menus.colours.teal') },   hex: 'var(--tag-teal)' },
  { value: 'blue',   get label() { return t('menus.colours.blue') },   hex: 'var(--tag-blue)' },
  { value: 'violet', get label() { return t('menus.colours.violet') }, hex: 'var(--tag-violet)' },
  { value: 'pink',   get label() { return t('menus.colours.pink') },   hex: 'var(--tag-pink)' },
]

const BY_VALUE = new Map(TAG_COLORS.map((color) => [color.value, color.hex]))

/**
 * CSS colour of a tag colour; unknown values fall back to gray.
 */
export function tagHex(color: string | null | undefined): string {
  return BY_VALUE.get(color as TagColor) ?? 'var(--tag-gray)'
}

/**
 * Inline style of a tag chip: tinted fill, coloured text and dot.
 */
export function tagStyle(color: string | null | undefined): Record<string, string> {
  const hex = tagHex(color)

  return {
    '--tag':       hex,
    color:         hex,
    background:    `color-mix(in srgb, ${hex} 13%, transparent)`,
    boxShadow:     `inset 0 0 0 1px color-mix(in srgb, ${hex} 22%, transparent)`,
  }
}

/**
 * A colour for a new tag, cycling through the palette by how many tags
 * already exist so neighbours differ.
 */
export function nextTagColor(existing: number): TagColor {
  const colors = TAG_COLORS.filter((color) => color.value !== 'gray')

  return colors[existing % colors.length]!.value
}

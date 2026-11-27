/**
 * The tag palette, matching the backend `TagColor` enum. Each colour is a
 * softened tone that stays legible on the Kuro ground; chips use it for
 * the dot and text, with a faint tinted fill.
 */

import type { TagColor } from '@/api/annotationTypes'

export const TAG_COLORS: { value: TagColor; label: string; hex: string }[] = [
  { value: 'gray',   label: 'Gray',   hex: '#9a9a9a' },
  { value: 'red',    label: 'Red',    hex: '#f07171' },
  { value: 'orange', label: 'Orange', hex: '#f0915c' },
  { value: 'amber',  label: 'Amber',  hex: '#e6b450' },
  { value: 'green',  label: 'Green',  hex: '#72c98f' },
  { value: 'teal',   label: 'Teal',   hex: '#4fc2ba' },
  { value: 'blue',   label: 'Blue',   hex: '#6ea8f2' },
  { value: 'violet', label: 'Violet', hex: '#a48cf2' },
  { value: 'pink',   label: 'Pink',   hex: '#ec80b6' },
]

const BY_VALUE = new Map(TAG_COLORS.map((color) => [color.value, color.hex]))

/**
 * Hex of a tag colour; unknown values fall back to gray.
 */
export function tagHex(color: string | null | undefined): string {
  return BY_VALUE.get(color as TagColor) ?? '#9a9a9a'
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

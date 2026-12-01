/**
 * How a vault looks in the vault column: its picture when it has one,
 * otherwise its initials on its colour (or on the neutral tile). An
 * uploaded photo is cropped to a square and scaled down in the browser
 * before it is sent, so the backend stores a small image.
 */

import { API_BASE } from '@/api/http'

export const SWATCHES = ['#c4553f', '#d08a3a', '#b9a23f', '#5f9a5c', '#3f8f8a', '#4a78b8', '#7a63b8', '#b2577f'] as const

export const PICTURE_SIZE = 128

export function initials(name: string): string {
  const parts = name.split(/[\s._-]+/).filter(Boolean)
  const letters = parts.length > 1 ? parts.slice(0, 2).map((part) => part[0]) : [...(parts[0] ?? '?')].slice(0, 2)

  return letters.join('').toUpperCase()
}

export function avatarUrl(vault: { id: number; avatar_version?: number | null }): string | null {
  return vault.avatar_version ? `${API_BASE}/vaults/${vault.id}/avatar` + `?v=${vault.avatar_version}` : null
}

/**
 * A photo as a square PNG data URL of `PICTURE_SIZE` pixels, cropped to
 * its centre.
 */
export async function squarePicture(file: File): Promise<string> {
  const bitmap = await createImageBitmap(file)
  const side = Math.min(bitmap.width, bitmap.height)
  const canvas = document.createElement('canvas')

  canvas.width = PICTURE_SIZE
  canvas.height = PICTURE_SIZE
  canvas.getContext('2d')?.drawImage(bitmap, (bitmap.width - side) / 2, (bitmap.height - side) / 2, side, side, 0, 0, PICTURE_SIZE, PICTURE_SIZE)
  bitmap.close()

  return canvas.toDataURL('image/png')
}

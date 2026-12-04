/**
 * Where the interface reads a program's picture: Phantom serves the copy
 * it downloaded from the platform (`docs/guides/programs.md`, "Pictures"),
 * so the page never loads anything from the platform itself.
 */

import { API_BASE } from '@/api/http'

export function programPictureUrl(program: { id: number; has_picture?: boolean }): string | null {
  return program.has_picture ? `${API_BASE}/bounty/programs/${program.id}/picture` : null
}

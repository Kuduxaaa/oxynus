/**
 * The menu of a signature in the catalogue (open, duplicate into an
 * editable copy, enable or disable, copy its id, delete a custom one in
 * the row), and the YAML of a copy.
 */

import type { SignatureTemplate } from '@/types'
import { grouped, type MenuItem } from './types'

export type SignatureAction = 'open' | 'duplicate' | 'enable' | 'disable' | 'copy' | 'delete'

export function signatureMenu(template: SignatureTemplate): MenuItem<SignatureAction>[] {
  return grouped<SignatureAction>(
    [
      { id: 'open',      label: 'Open', icon: 'signature', shortcut: '↵' },
      { id: 'duplicate', label: 'Duplicate as custom', icon: 'copy' },
      template.is_active ? { id: 'disable', label: 'Disable', icon: 'pause' } : { id: 'enable', label: 'Enable', icon: 'play' },
    ],
    [
      { id: 'copy', label: 'Copy signature id', icon: 'copy' },
    ],
    [
      template.source === 'user' && { id: 'delete', label: 'Delete…', icon: 'trash', danger: true, shortcut: 'Del', handoff: true },
    ],
  )
}

/**
 * The YAML of an editable copy: only the top-level `id` and `name`
 * lines are rewritten; the backend parses and validates the result.
 */
export function signatureCopy(yaml: string, signatureId: string, name: string): string {
  return yaml
    .replace(/^id:.*$/m, `id: ${signatureId}-copy`)
    .replace(/^name:.*$/m, `name: ${JSON.stringify(`${name} (copy)`)}`)
}

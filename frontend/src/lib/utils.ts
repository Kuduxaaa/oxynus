/**
 * Class name helper shared by the shadcn-vue primitives.
 */

import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

/**
 * Merge conditional class lists, letting later Tailwind utilities win over
 * earlier conflicting ones.
 */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

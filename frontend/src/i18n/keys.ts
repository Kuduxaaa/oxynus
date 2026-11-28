/**
 * Message keys as types: every dotted path to a string of the English
 * catalogue. `t` takes only these, so a mistyped or removed key fails
 * the type check instead of showing the raw key on screen.
 */

import type { Messages } from './en'

type Leaves<T, Prefix extends string = ''> = {
  [K in keyof T & string]: T[K] extends string ? `${Prefix}${K}` : Leaves<T[K], `${Prefix}${K}.`>
}[keyof T & string]

export type MessageKey = Leaves<Messages>

export type Named = Record<string, string | number>

/**
 * Catalogue parity: every language has exactly the keys of English, the
 * same placeholders in every message, the plural forms its language
 * needs, and messages the vue-i18n compiler accepts.
 */

import { baseCompile } from '@intlify/message-compiler'
import { describe, expect, it } from 'vitest'
import en from '@/i18n/en'
import ru from '@/i18n/ru'
import { formsOf, pluralRules } from '@/i18n/plural'

type Tree = { [key: string]: string | Tree }

const LANGUAGES: Record<string, Tree> = { ru: ru as unknown as Tree }

/**
 * Every dotted key with its message.
 */
function flatten(tree: Tree, prefix = ''): Map<string, string> {
  const out = new Map<string, string>()

  for (const [key, value] of Object.entries(tree)) {
    const path = prefix ? `${prefix}.${key}` : key

    if (typeof value === 'string') {
      out.set(path, value)
    } else {
      flatten(value, path).forEach((message, child) => out.set(child, message))
    }
  }

  return out
}

/**
 * The named placeholders of a message, sorted and without duplicates.
 */
function placeholders(message: string): string[] {
  return [...new Set([...message.matchAll(/\{\s*([A-Za-z_][\w]*)\s*\}/g)].map((match) => match[1]!))].sort()
}

function forms(message: string): number {
  return message.split(/(?<!\{'?)\|(?!'?\})/).length
}

const english = flatten(en as unknown as Tree)

describe('i18n catalogue', () => {
  for (const [language, tree] of Object.entries(LANGUAGES)) {
    const other = flatten(tree)

    it(`${language} has the same keys as en`, () => {
      expect([...other.keys()].sort()).toEqual([...english.keys()].sort())
    })

    it(`${language} uses the same placeholders as en`, () => {
      const differ = [...english].filter(([key, message]) => placeholders(message).join() !== placeholders(other.get(key) ?? '').join())

      expect(differ.map(([key]) => key)).toEqual([])
    })

    it(`${language} writes every plural form`, () => {
      const wrong = [...english]
        .filter(([, message]) => forms(message) > 1)
        .filter(([key]) => forms(other.get(key) ?? '') !== formsOf(language))

      expect(wrong.map(([key]) => key)).toEqual([])
    })

    it(`${language} messages compile`, () => {
      const broken = [...other].filter(([, message]) => {
        let failed = false

        baseCompile(message, { onError: () => (failed = true) })

        return failed
      })

      expect(broken.map(([key]) => key)).toEqual([])
    })
  }

  it('en messages compile and plural messages have two forms', () => {
    const broken = [...english].filter(([, message]) => {
      let failed = false

      baseCompile(message, { onError: () => (failed = true) })

      return failed || forms(message) > 2
    })

    expect(broken.map(([key]) => key)).toEqual([])
  })

  it('picks Russian plural forms', () => {
    const pick = (count: number) => pluralRules.ru!(count, 3)

    expect([1, 21, 101].map(pick)).toEqual([0, 0, 0])
    expect([2, 3, 4, 22, 34].map(pick)).toEqual([1, 1, 1, 1, 1])
    expect([0, 5, 11, 12, 14, 25, 100].map(pick)).toEqual([2, 2, 2, 2, 2, 2, 2])
    expect(pick(1.5)).toBe(1)
  })

  it('picks English plural forms', () => {
    expect([1, 0, 2, 7].map((count) => pluralRules.en!(count, 2))).toEqual([0, 1, 1, 1])
  })
})

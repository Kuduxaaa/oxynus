import { computed } from 'vue'
import { useData } from 'vitepress'

import { en } from './en'
import { ru } from './ru'

import type { ComputedRef } from 'vue'
import type { KuroStrings } from './en'

export type { KuroStrings }

/**
 * Language of the Kuro theme's own strings.
 */
export type KuroLang = 'en' | 'ru'

const catalogues: Record<KuroLang, KuroStrings> = { en, ru }

/**
 * English page paths, relative to docs/, that have a Russian
 * counterpart. The config publishes them as `themeConfig.kuroTranslated`.
 */
function translatedPages(theme: Record<string, any>): Set<string> {
  return new Set<string>(theme.kuroTranslated ?? [])
}

/**
 * The page's language and the Kuro strings in it, plus `link()`, which
 * points a site link at the same page in the page's language: under
 * `/ru/` when that page is translated, under `/en/` otherwise.
 */
export function useKuro(): {
  lang    : ComputedRef<KuroLang>
  strings : ComputedRef<KuroStrings>
  link    : (path: string) => string
} {
  const { localeIndex, theme } = useData()

  const lang    = computed<KuroLang>(() => (localeIndex.value === 'ru' ? 'ru' : 'en'))
  const strings = computed<KuroStrings>(() => catalogues[lang.value])

  /**
   * Localized site link.
   *
   * @param path Site link without a language, such as `/roadmap/status`,
   *             or one already under `/en/`.
   */
  const link = (path: string): string => {
    if (/^https?:/.test(path)) {
      return path
    }

    const logical = path.replace(/^\/en\//, '/')
    const bare    = logical.replace(/^\//, '').replace(/#.*$/, '')
    const source  = bare === '' || bare.endsWith('/') ? `${bare}index.md` : `${bare}.md`

    return lang.value === 'ru' && translatedPages(theme.value).has(source) ? `/ru${logical}` : `/en${logical}`
  }

  return { lang, strings, link }
}

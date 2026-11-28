import { computed } from 'vue'
import { useData } from 'vitepress'

import type { ComputedRef } from 'vue'

/**
 * One entry of the language switch.
 */
export interface LocaleLink {
  text     : string
  link     : string
  lang     : string
  exact    : boolean
  current? : boolean
}

/**
 * Language links that know which pages are translated.
 *
 * Replaces the default theme's `useLangs` (aliased in the config), so the
 * navbar switch, the "…" menu and the mobile menu all behave the same.
 * VitePress maps a page to the same path in the other locale even when it
 * does not exist there; here a page without a translation sends the
 * reader to the nearest translated parent (`/ru/roadmap/` for a roadmap
 * tracker) or the locale's home, and drops the fragment, which only
 * matches on the same page. Every page is published under its language
 * (`en/…`, `ru/…`), English being the complete set; English is the
 * `root` locale published under `en/`.
 *
 * @param options `correspondingLink: false` links every locale to its home.
 */
export function useLangs({ correspondingLink = false } = {}): {
  localeLinks : ComputedRef<LocaleLink[]>
  currentLang : ComputedRef<{ label?: string, link: string }>
  allLinks    : ComputedRef<LocaleLink[]>
} {
  const { site, localeIndex, page, theme, hash } = useData()

  const prefixOf = (key: string): string => (key === 'root' ? 'en/' : `${key}/`)

  const currentLang = computed(() => ({
    label : site.value.locales[localeIndex.value]?.label,
    link  : site.value.locales[localeIndex.value]?.link || (localeIndex.value === 'root' ? '/' : `/${localeIndex.value}/`),
  }))

  const translated = computed(() => new Set<string>(theme.value.kuroTranslated ?? []))

  /**
   * Whether a locale has the English page at `path`.
   *
   * @param key  Locale key.
   * @param path English page path relative to docs/.
   */
  const exists = (key: string, path: string): boolean => key === 'root' || translated.value.has(path)

  /**
   * URL of a page, clean or with `.html` as the site is configured.
   *
   * @param path Page path relative to docs/.
   */
  const url = (path: string): string => {
    const clean = path.replace(/(^|\/)index\.md$/, '$1').replace(/\.md$/, site.value.cleanUrls ? '' : '.html')

    return `/${clean}`
  }

  /**
   * Link for one locale: the same page, a translated parent, or home.
   *
   * @param key Locale key; the English page path comes from the current page.
   */
  const target = (key: string): { link: string, exact: boolean } => {
    const current = page.value.relativePath ?? ''
    const english = current.slice(prefixOf(localeIndex.value).length)
    const prefix  = prefixOf(key)

    if (!correspondingLink || !english || page.value.isNotFound) {
      return { link: url(`${prefix}index.md`), exact: false }
    }

    if (exists(key, english)) {
      return { link: url(`${prefix}${english}`) + hash.value, exact: true }
    }

    const parts = english.split('/').slice(0, -1)

    while (parts.length > 0) {
      const parent = `${parts.join('/')}/index.md`

      if (exists(key, parent)) {
        return { link: url(`${prefix}${parent}`), exact: false }
      }

      parts.pop()
    }

    return { link: url(`${prefix}index.md`), exact: false }
  }

  const allLinks = computed<LocaleLink[]>(() =>
    Object.entries(site.value.locales).map(([key, value]) => ({
      text    : value.label ?? key,
      lang    : value.lang ?? key,
      current : key === localeIndex.value,
      ...target(key),
    })),
  )

  const localeLinks = computed<LocaleLink[]>(() => allLinks.value.filter((locale) => !locale.current))

  return { localeLinks, currentLang, allLinks }
}

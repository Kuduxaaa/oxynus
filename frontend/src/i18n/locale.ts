/**
 * The interface language preference.
 *
 * A UI preference, so it lives in localStorage under `phantom.ui.locale`.
 * Without a saved choice the browser language decides: Russian for any
 * `ru*` language, English otherwise. Outside a browser (tests, tooling)
 * it is always English.
 */

export const LOCALES = ['en', 'ru'] as const

export type Locale = (typeof LOCALES)[number]

export const DEFAULT_LOCALE: Locale = 'en'

export const LOCALE_KEY = 'phantom.ui.locale'

/**
 * Each language's own name, shown in the language picker as is.
 */
export const LOCALE_NAMES: Record<Locale, string> = {
  en: 'English',
  ru: 'Русский',
}

/**
 * Whether a value names a supported language.
 */
export function isLocale(value: unknown): value is Locale {
  return typeof value === 'string' && (LOCALES as readonly string[]).includes(value)
}

/**
 * The language the browser prefers first: Russian for `ru*`, else English.
 */
export function browserLocale(language: string | undefined): Locale {
  return language?.toLowerCase().startsWith('ru') ? 'ru' : DEFAULT_LOCALE
}

/**
 * The language to start with: the saved one, else the browser's.
 */
export function initialLocale(): Locale {
  if (typeof window === 'undefined') {
    return DEFAULT_LOCALE
  }

  try {
    const saved = window.localStorage.getItem(LOCALE_KEY)

    if (isLocale(saved)) {
      return saved
    }
  } catch {
    return DEFAULT_LOCALE
  }

  return browserLocale(window.navigator.languages?.[0] ?? window.navigator.language)
}

/**
 * Remember the chosen language and mark the document with it.
 */
export function persistLocale(locale: Locale): void {
  if (typeof window === 'undefined') {
    return
  }

  document.documentElement.lang = locale

  try {
    window.localStorage.setItem(LOCALE_KEY, locale)
  } catch {
    return
  }
}

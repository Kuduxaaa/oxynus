/**
 * Phantom's interface languages, through vue-i18n (Composition API).
 *
 * `t(key, named?)` translates a message, `tn(key, count, named?)` picks
 * the plural form for a count and fills `{count}` with it formatted for
 * the language. Both are reactive: a template or computed that calls them
 * renders again when the language changes. They work outside components
 * too (menu builders, stores, formatters), always in the active language.
 *
 * English is the fallback for anything a language lacks. The active
 * language is changed with `setLocale` (also exposed by `useLocale`).
 */

import { createI18n } from 'vue-i18n'
import en from './en'
import type { MessageKey, Named } from './keys'
import { type Locale, initialLocale, isLocale, persistLocale } from './locale'
import { pluralRules } from './plural'
import ru from './ru'

export type { MessageKey, Named } from './keys'
export { LOCALES, LOCALE_NAMES, type Locale } from './locale'

const start = initialLocale()

export const i18n = createI18n({
  legacy:          false,
  globalInjection: true,
  locale:          start,
  fallbackLocale:  'en',
  messages:        { en, ru },
  pluralRules,
  missingWarn:     import.meta.env.DEV,
  fallbackWarn:    false,
})

if (typeof document !== 'undefined') {
  document.documentElement.lang = start
}

/**
 * The active language.
 */
export function activeLocale(): Locale {
  const value = i18n.global.locale.value

  return isLocale(value) ? value : 'en'
}

/**
 * Switch the interface language at runtime, remember it and update
 * `<html lang>`. Unknown values are ignored.
 */
export function setLocale(locale: string): void {
  if (!isLocale(locale)) {
    return
  }

  i18n.global.locale.value = locale
  persistLocale(locale)
}

/**
 * Translate a message, filling its `{name}` placeholders.
 */
export function t(key: MessageKey, named?: Named): string {
  return named ? i18n.global.t(key, named) : i18n.global.t(key)
}

/**
 * Translate a message with plural forms (`one | other` in English,
 * `one | few | many` in Russian) for `count`, which also fills
 * `{count}`, formatted with the language's digit grouping.
 */
export function tn(key: MessageKey, count: number, named: Named = {}): string {
  return i18n.global.t(key, { count: new Intl.NumberFormat(activeLocale()).format(count), ...named }, count)
}

/**
 * The interface language for components and flows (Settings, onboarding):
 * the active language as a reactive value, the languages to offer with
 * their own names, and `setLocale`, which switches at runtime without a
 * reload, remembers the choice and updates `<html lang>`.
 */

import { computed } from 'vue'
import { LOCALES, LOCALE_NAMES, type Locale, activeLocale, setLocale } from '@/i18n'

export interface LocaleOption {
  value: Locale
  label: string
}

const OPTIONS: LocaleOption[] = LOCALES.map((value) => ({ value, label: LOCALE_NAMES[value] }))

export function useLocale() {
  const locale = computed<Locale>({
    get: () => activeLocale(),
    set: (value) => setLocale(value),
  })

  return {
    locale,
    options: OPTIONS,
    setLocale,
  }
}

export { setLocale }

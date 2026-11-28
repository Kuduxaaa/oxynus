/**
 * The app's colour theme, shared by every caller (Settings, a first-run
 * onboarding, the notes editor and graph).
 *
 * `startTheme()` runs once at boot: it keeps `data-theme`, `color-scheme`
 * and the theme-color meta on <html> in step with the resolved theme and
 * follows the system scheme live while the preference is `system`.
 * `setTheme()` changes and remembers the preference.
 */

import { computed, readonly, ref, watch } from 'vue'
import { parseTheme, resolveTheme, THEME_KEY, type ResolvedTheme, type ThemePreference } from '@/utils/theme'

const SYSTEM_DARK = '(prefers-color-scheme: dark)'

/**
 * The stored preference, or the default when storage is unavailable.
 */
function readStored(): ThemePreference {
  try {
    return parseTheme(window.localStorage.getItem(THEME_KEY))
  } catch {
    return parseTheme(null)
  }
}

const preference = ref<ThemePreference>(typeof window === 'undefined' ? parseTheme(null) : readStored())
const systemDark = ref<boolean>(typeof window === 'undefined' || window.matchMedia?.(SYSTEM_DARK).matches !== false)
const resolved = computed<ResolvedTheme>(() => resolveTheme(preference.value, systemDark.value))

let started = false

/**
 * Paint a resolved theme onto the document.
 */
function apply(theme: ResolvedTheme): void {
  const root = document.documentElement

  root.dataset.theme = theme
  root.style.colorScheme = theme

  const color = getComputedStyle(root).getPropertyValue('--theme-color').trim()
  const meta = document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')

  if (meta && color) {
    meta.content = color
  }
}

/**
 * Bind the theme to the document; safe to call more than once.
 */
export function startTheme(): void {
  if (started) {
    return
  }

  started = true
  window.matchMedia?.(SYSTEM_DARK).addEventListener('change', (event) => (systemDark.value = event.matches))
  watch(resolved, apply, { immediate: true })
}

/**
 * Change the theme preference and remember it.
 */
export function setTheme(next: ThemePreference): void {
  preference.value = parseTheme(next)

  try {
    window.localStorage.setItem(THEME_KEY, preference.value)
  } catch {
    return
  }
}

export function useTheme() {
  return {
    preference: readonly(preference),
    resolved,
    setTheme,
  }
}

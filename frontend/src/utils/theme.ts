/**
 * The colour theme as a UI preference: `dark` (Kuro, the default),
 * `light` (Shiro) or `system`, which follows the operating system's
 * `prefers-color-scheme`. Only the preference is stored, in localStorage
 * under `phantom.theme`; the resolved theme lands on <html> as
 * `data-theme`. index.html repeats `parseTheme` + `resolveTheme` in its
 * inline script so the first paint already has the right colours.
 */

export type ThemePreference = 'dark' | 'light' | 'system'

export type ResolvedTheme = 'dark' | 'light'

export const THEME_KEY = 'phantom.theme'

export const THEME_PREFERENCES: readonly ThemePreference[] = ['dark', 'light', 'system']

export const DEFAULT_THEME: ThemePreference = 'dark'

/**
 * A stored value as a preference; anything unknown is the default.
 */
export function parseTheme(value: unknown): ThemePreference {
  return THEME_PREFERENCES.includes(value as ThemePreference) ? (value as ThemePreference) : DEFAULT_THEME
}

/**
 * The theme to paint for a preference, given whether the system asks
 * for a dark scheme.
 */
export function resolveTheme(preference: ThemePreference, systemDark: boolean): ResolvedTheme {
  if (preference === 'system') {
    return systemDark ? 'dark' : 'light'
  }

  return preference
}

/**
 * Key under which the docs remember the reader's language in
 * localStorage. The theme writes it on every page view; the redirect
 * page at the site root reads it first.
 */
export const languageKey = 'phantom.docs.lang'

/**
 * Remember the language of the page being read. Storage can be missing
 * or blocked (private windows, previews); the choice is then simply not
 * kept and the root falls back to the browser's languages.
 *
 * @param lang Language code, `en` or `ru`.
 */
export function rememberLanguage(lang: string): void {
  try {
    window.localStorage.setItem(languageKey, lang)
  } catch {
    return
  }
}

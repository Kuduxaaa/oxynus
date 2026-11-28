/**
 * Where a navigation goes while first-run setup is pending.
 *
 * A workstation the backend reports as not set up opens the onboarding
 * (`/welcome`) before the app shell, whatever address was asked for.
 * Once setup is complete, `/welcome` is only reachable on purpose:
 * `?again=1` (Settings → Appearance → Run setup again) or, in a
 * development build, `?preview=1`, which walks the flow without marking
 * setup as finished. When the setup state is unknown (backend offline)
 * nothing is redirected and the shell shows its offline state.
 */

import type { SetupState } from '@/api/types'

export const WELCOME_PATH = '/welcome'

export type WelcomeMode = 'first' | 'again' | 'preview'

export interface Destination {
  path:  string
  query: Record<string, unknown>
}

export type SetupRedirect = { path: string; query?: Record<string, string>; replace: true } | null

/**
 * The value of a query flag, whether it came as one value or a list.
 */
function flag(query: Record<string, unknown>, name: string): boolean {
  const value = query[name]
  const first = Array.isArray(value) ? value[0] : value

  return first === '1' || first === 'true'
}

/**
 * How the onboarding was opened, from the query of `/welcome`; preview
 * counts only in a development build.
 */
export function welcomeMode(query: Record<string, unknown>, dev: boolean): WelcomeMode {
  if (dev && flag(query, 'preview')) {
    return 'preview'
  }

  if (flag(query, 'again')) {
    return 'again'
  }

  return 'first'
}

/**
 * The redirect a navigation needs, or null to let it through. `state`
 * is null when the backend could not be asked.
 */
export function setupRedirect(to: Destination, state: SetupState | null, dev: boolean): SetupRedirect {
  if (state === null) {
    return null
  }

  const welcome = to.path === WELCOME_PATH

  if (!state.completed) {
    return welcome ? null : { path: WELCOME_PATH, replace: true }
  }

  if (welcome && welcomeMode(to.query, dev) === 'first') {
    return { path: '/', replace: true }
  }

  return null
}

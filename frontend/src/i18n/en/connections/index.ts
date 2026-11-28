/**
 * English: Settings connections, access, activity and Claude Code steps,
 * one module per concern.
 */

import access from './access'
import claudeCode from './claudeCode'
import grants from './grants'
import overview from './overview'
import providers from './providers'

const connections = {
  ...access,
  claudeCode,
  grants,
  overview,
  providers,
}

export type ConnectionsMessages = typeof connections

export default connections

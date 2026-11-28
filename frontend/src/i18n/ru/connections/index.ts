/**
 * Russian: Settings connections, access, activity and Claude Code steps.
 */

import type { ConnectionsMessages } from '../../en/connections'
import access from './access'
import claudeCode from './claudeCode'
import grants from './grants'
import overview from './overview'
import providers from './providers'

const connections: ConnectionsMessages = {
  ...access,
  claudeCode,
  grants,
  overview,
  providers,
}

export default connections

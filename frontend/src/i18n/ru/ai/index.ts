/**
 * Russian: the AI & Agents module of Settings.
 */

import type { AiMessages } from '../../en/ai'
import access from './access'
import composer from './composer'
import overview from './overview'

const ai: AiMessages = {
  ...overview,
  ...access,
  ...composer,
}

export default ai

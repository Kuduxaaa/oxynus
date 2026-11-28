/**
 * English: the AI & Agents module of Settings, one sub-module per part
 * (overview, access and connection rows, the composer and its flows).
 */

import access from './access'
import composer from './composer'
import overview from './overview'

const ai = {
  ...overview,
  ...access,
  ...composer,
}

export type AiMessages = typeof ai

export default ai

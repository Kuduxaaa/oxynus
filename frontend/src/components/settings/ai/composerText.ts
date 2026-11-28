/**
 * Title and description of the AI composer for each step, in the
 * interface language.
 */

import type { AiSheet, BridgeClient } from '@/composables/useAiComposer'
import { bridgeClients } from '@/composables/useBridgeFlow'
import { t } from '@/i18n'

export interface SheetText {
  title:       string
  description: string
}

/**
 * The words for the sheet's current step.
 */
export function sheetText(sheet: AiSheet | null, kind: 'choose' | 'standard' | 'bridge', preset: string | null, client: BridgeClient | null): SheetText {
  if (!sheet) {
    return { title: t('ai.sheet.add'), description: '' }
  }

  if (sheet.mode === 'issued') {
    return {
      title:       sheet.rotated ? t('ai.sheet.issuedRotated', { name: sheet.issued.token.name }) : t('ai.sheet.issuedReady', { name: sheet.issued.token.name }),
      description: t('ai.sheet.issuedLead'),
    }
  }

  if (sheet.mode === 'provider') {
    return { title: t('ai.sheet.editName', { name: sheet.provider.display_name }), description: t('ai.sheet.editProvider') }
  }

  if (sheet.mode === 'token') {
    return { title: t('ai.sheet.editName', { name: sheet.token.name }), description: t('ai.sheet.editToken') }
  }

  if (kind === 'standard') {
    return {
      title:       preset ? t('ai.sheet.addPreset', { name: preset }) : t('ai.sheet.addStandard'),
      description: preset ? t('ai.sheet.presetLead') : t('ai.sheet.standardLead'),
    }
  }

  if (kind === 'bridge') {
    const choice = bridgeClients().find((item) => item.key === client)

    return {
      title:       choice ? t('ai.sheet.connectClient', { name: choice.title }) : t('ai.sheet.addBridge'),
      description: choice ? t('ai.sheet.clientLead') : t('ai.sheet.bridgeLead'),
    }
  }

  return { title: t('ai.sheet.add'), description: t('ai.sheet.addLead') }
}

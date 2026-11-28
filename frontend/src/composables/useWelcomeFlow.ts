/**
 * The state of the first-run onboarding: the current step, the first
 * vault form (`useVaultForm`) and the agent connection (`useBridgeFlow`,
 * the same flow as Settings → AI & Agents → Add connection → Bridge).
 *
 * The vault and the token are real backend objects, created only when
 * the user presses Create; language and theme are UI preferences applied
 * as soon as they are picked. An issued token stays in memory until the
 * onboarding closes, so moving between steps never loses it. Finishing
 * marks setup as complete (not in a development preview) and opens the
 * app on the active vault. Step rules live in `utils/setup/steps.ts`.
 */

import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { TokenIssued } from '@/api/connectionsTypes'
import type { Vault } from '@/types'
import type { BridgeClient } from '@/composables/useAiComposer'
import { useBridgeFlow } from '@/composables/useBridgeFlow'
import { useVaultForm } from '@/composables/useVaultForm'
import { t } from '@/i18n'
import { useSetupStore } from '@/stores/setup'
import type { WelcomeMode } from '@/utils/setup/guard'
import {
  type AgentStage, type FlowFacts, type PrimaryAction, type StepKey,
  canGoBack, canRunPrimary, nextStep, previousStep, primaryAction, stepIndex, vaultRequired,
} from '@/utils/setup/steps'

export interface IssuedAgent {
  issued: TokenIssued
  client: BridgeClient
}

export function useWelcomeFlow(mode: WelcomeMode) {
  const router = useRouter()
  const setup = useSetupStore()

  const vault = useVaultForm()
  const bridge = useBridgeFlow()

  const step = ref<StepKey>('language')
  const existing = ref<number>(setup.state?.vaults ?? 0)
  const created = ref<Vault | null>(null)
  const agent = ref<IssuedAgent | null>(null)
  const opening = ref<boolean>(false)
  const error = ref<string | null>(null)

  const agentStage = computed<AgentStage>(() => {
    if (agent.value) {
      return 'issued'
    }

    return bridge.client.value ? 'form' : 'pick'
  })

  const facts = computed<FlowFacts>(() => ({
    vaultRequired: vaultRequired(mode, existing.value) && created.value === null,
    vaultCreated:  created.value !== null,
    vaultDraft:    vault.touched.value,
    vaultValid:    vault.valid.value,
    agentStage:    agentStage.value,
    tokenValid:    bridge.form.problem.value === null,
    busy:          vault.submitting.value || bridge.saving.value || opening.value,
  }))

  const action = computed<PrimaryAction>(() => primaryAction(step.value, facts.value))
  const ready = computed<boolean>(() => canRunPrimary(step.value, facts.value))
  const backable = computed<boolean>(() => canGoBack(step.value, facts.value))

  /**
   * Move to the step after this one.
   */
  function advance(): void {
    error.value = null
    step.value = nextStep(step.value)
  }

  /**
   * One step back; inside the agent step, from the token form back to
   * the client list first.
   */
  function back(): void {
    if (!backable.value) {
      return
    }

    error.value = null

    if (step.value === 'agent' && agentStage.value === 'form') {
      bridge.clear()

      return
    }

    step.value = previousStep(step.value) ?? step.value
  }

  /**
   * Leave the agent step without a connection.
   */
  function later(): void {
    bridge.clear()
    advance()
  }

  /**
   * Mark setup as finished (not in a preview) and open the app.
   */
  async function finish(): Promise<void> {
    opening.value = true
    error.value = null

    try {
      if (mode !== 'preview') {
        await setup.complete()
      }

      await router.replace('/')
    } catch (failure) {
      error.value = t('welcome.summary.failed', { error: failure instanceof Error ? failure.message : String(failure) })
    } finally {
      opening.value = false
    }
  }

  /**
   * Run the footer's primary action.
   */
  async function primary(): Promise<void> {
    if (!ready.value) {
      return
    }

    const current = action.value

    if (current === 'createVault') {
      const made = await vault.submit()

      if (made) {
        created.value = made
        advance()
      }

      return
    }

    if (current === 'createToken') {
      const client = bridge.client.value ?? 'claude_code'
      const issued = await bridge.submit()

      if (issued) {
        agent.value = { issued, client }
      }

      return
    }

    if (current === 'open') {
      await finish()

      return
    }

    advance()
  }

  /**
   * Jump to a step already passed (from the progress rail).
   */
  function visit(target: StepKey): void {
    if (!facts.value.busy && stepIndex(target) < stepIndex(step.value)) {
      error.value = null
      step.value = target
    }
  }

  return { mode, step, existing, vault, bridge, created, agent, opening, error, facts, action, ready, backable, agentStage, advance, back, later, primary, visit }
}

export type WelcomeFlow = ReturnType<typeof useWelcomeFlow>

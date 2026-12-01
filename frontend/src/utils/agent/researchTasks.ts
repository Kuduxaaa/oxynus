/**
 * Ready research tasks for the agent: triage a finding, explain a
 * request, draft a report, summarise a vault's research
 * (`docs/agents/ai-evaluation.md`, Research tasks).
 *
 * Each builds what the composer receives: the object as a reference, the
 * built-in skill that holds the method, and an instruction that asks for
 * evidence-linked output (citations as `[[kind:id]]`, observation before
 * inference, unverified claims marked). Nothing is sent: the user reads
 * the draft, changes it if they want, and sends it.
 */

import type { AttachedRef } from '@/utils/agent/refs'

export type ResearchTask = 'triage' | 'explain' | 'draft' | 'summarise'

export interface TaskDraft {
  refs: AttachedRef[]
  text: string
}

const EVIDENCE = 'Cite every object you rely on as [[kind:id]], say what the evidence shows before what you infer, and mark anything you did not verify.'

function skill(id: string, label: string): AttachedRef {
  return { kind: 'skill', id, label }
}

/**
 * Triage a finding: is it real, how severe, what is missing.
 */
export function triageDraft(finding: { id: number; title: string }): TaskDraft {
  return {
    refs: [{ kind: 'finding', id: finding.id, label: finding.title }, skill('finding-validation', 'Finding validation'), skill('severity-assessment', 'Severity assessment')],
    text: `Triage [[finding:${finding.id}]]. Read it and the requests it rests on, then give a verdict (confirmed, needs more evidence, or false positive) with your confidence, the severity you would assign and why, and the evidence still missing. ${EVIDENCE}`,
  }
}

/**
 * Explain a captured request and response.
 */
export function explainDraft(flow: { id: number; label: string }): TaskDraft {
  return {
    refs: [{ kind: 'flow', id: flow.id, label: flow.label }],
    text: `Explain [[flow:${flow.id}]]: what the request does, what the response tells us, which parameters, headers or tokens matter for security testing, and what you would test next within scope. ${EVIDENCE}`,
  }
}

/**
 * Draft a report's empty sections from its findings and evidence.
 */
export function draftReportDraft(report: { id: number; title: string }): TaskDraft {
  return {
    refs: [{ kind: 'report', id: report.id, label: report.title }, skill('professional-reporting', 'Professional reporting')],
    text: `Draft the empty or thin sections of [[report:${report.id}]] from its findings and their evidence, as proposed section updates I can review. Do not change findings or the report's status. ${EVIDENCE}`,
  }
}

/**
 * Summarise the research of the vault.
 */
export function summariseDraft(vault: { id: number; name: string }): TaskDraft {
  return {
    refs: [{ kind: 'vault', id: vault.id, label: vault.name }, skill('research-memory', 'Research memory')],
    text: `Summarise the research in this vault: the findings by severity and state, what was tested and what was not, open questions, and the most promising next steps within scope. ${EVIDENCE}`,
  }
}

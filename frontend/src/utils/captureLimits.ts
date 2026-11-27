/**
 * Byte units and limit checks for the capture and retention settings.
 * The ranges mirror `backend/app/core/capture/limits.py`; the backend
 * validates again and stays the authority.
 */

import type { CaptureRule, CaptureSettings, CaptureSettingsInput, RetentionPolicy } from '@/api/captureTypes'

export type ByteUnit = 'KiB' | 'MiB' | 'GiB'

export const KIB = 1024
export const MIB = 1024 * KIB
export const GIB = 1024 * MIB

export const UNIT_BYTES: Record<ByteUnit, number> = { KiB: KIB, MiB: MIB, GiB: GIB }

export const BODY_RANGE = { min: KIB, max: 64 * MIB }
export const BUDGET_RANGE = { min: MIB, max: 4 * GIB }
export const DEFAULT_BUDGET = 128 * MIB
export const WS_FRAMES_RANGE = { min: 1, max: 1_000_000 }
export const WS_BYTES_RANGE = { min: 0, max: 4 * GIB }
export const DEFAULT_WS_FRAMES = 10_000
export const DEFAULT_WS_BYTES = 32 * MIB
export const INTERVAL_RANGE = { min: 1, max: 1440 }
export const MAX_AGE_DAYS = 36_500
export const MAX_RULES = 200

/**
 * The largest unit in which a byte count is a whole or near-whole number,
 * for editing (e.g. 524288 → 512 KiB, 134217728 → 128 MiB).
 */
export function toUnit(bytes: number): { value: number; unit: ByteUnit } {
  for (const unit of ['GiB', 'MiB', 'KiB'] as const) {
    if (bytes >= UNIT_BYTES[unit] && bytes % UNIT_BYTES[unit] === 0) {
      return { value: bytes / UNIT_BYTES[unit], unit }
    }
  }

  return { value: Math.round((bytes / KIB) * 100) / 100, unit: 'KiB' }
}

/**
 * Bytes for a value in a unit, rounded to a whole byte.
 */
export function fromUnit(value: number, unit: ByteUnit): number {
  return Math.round(value * UNIT_BYTES[unit])
}

/**
 * Readable size: "512 KiB", "1.5 MiB", "35.6 MiB", "2 GiB", "940 B".
 */
export function formatSize(bytes: number): string {
  if (bytes < KIB) {
    return `${bytes} B`
  }

  const unit: ByteUnit = bytes >= GIB ? 'GiB' : bytes >= MIB ? 'MiB' : 'KiB'
  const value = bytes / UNIT_BYTES[unit]

  return `${value >= 100 || Number.isInteger(value) ? Math.round(value) : value.toFixed(1)} ${unit}`
}

/**
 * Why a byte limit is out of range, or null when it is fine.
 */
export function rangeError(bytes: number, range: { min: number; max: number }): string | null {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return 'Enter a positive size'
  }

  if (bytes < range.min) {
    return `At least ${formatSize(range.min)}`
  }

  return bytes > range.max ? `At most ${formatSize(range.max)}` : null
}

/**
 * Why the body limit and memory budget do not fit together, or null.
 */
export function memoryError(body: number, budget: number): string | null {
  return rangeError(body, BODY_RANGE) ?? rangeError(budget, BUDGET_RANGE) ?? (budget < body ? 'The memory budget must be at least the body limit' : null)
}

/**
 * Why the WebSocket session limits are out of range, or null.
 */
export function wsLimitsError(frames: number, bytes: number): string | null {
  if (!Number.isInteger(frames) || frames < WS_FRAMES_RANGE.min || frames > WS_FRAMES_RANGE.max) {
    return 'Messages per session must be 1 to 1,000,000'
  }

  if (!Number.isFinite(bytes) || bytes < WS_BYTES_RANGE.min || bytes > WS_BYTES_RANGE.max) {
    return `Stored bytes per session must be 0 to ${formatSize(WS_BYTES_RANGE.max)}`
  }

  return null
}

/**
 * Why a retention policy is invalid, or null.
 */
export function retentionError(policy: RetentionPolicy): string | null {
  if (!Number.isInteger(policy.interval_minutes) || policy.interval_minutes < INTERVAL_RANGE.min || policy.interval_minutes > INTERVAL_RANGE.max) {
    return 'Run every 1 to 1440 minutes'
  }

  if (policy.max_flows !== null && (!Number.isInteger(policy.max_flows) || policy.max_flows < 1)) {
    return 'Keep at least one flow'
  }

  if (policy.max_age_days !== null && (!Number.isInteger(policy.max_age_days) || policy.max_age_days < 1 || policy.max_age_days > MAX_AGE_DAYS)) {
    return 'Age must be 1 to 36,500 days'
  }

  if (policy.max_body_bytes !== null && policy.max_body_bytes < 0) {
    return 'Body size cannot be negative'
  }

  return null
}

/**
 * Whether a policy has at least one limit, without which it does nothing.
 */
export function hasLimit(policy: Pick<RetentionPolicy, 'max_flows' | 'max_body_bytes' | 'max_age_days'>): boolean {
  return policy.max_flows !== null || policy.max_body_bytes !== null || policy.max_age_days !== null
}

/**
 * The PUT body that keeps the current capture settings with a change
 * applied. Values equal to the backend defaults are sent as null, so the
 * setting keeps following the default instead of pinning it.
 */
export function captureInput(settings: CaptureSettings, change: Partial<CaptureSettingsInput> = {}): CaptureSettingsInput {
  const merged = {
    in_scope_only:       settings.in_scope_only,
    exclude_static:      settings.exclude_static,
    rules:               settings.rules.map((rule) => ({ ...rule })),
    max_body_bytes:      settings.max_body_bytes as number | null,
    memory_budget_bytes: settings.memory_budget_bytes as number | null,
    ws_max_frames:       settings.ws_max_frames as number | null,
    ws_max_bytes:        settings.ws_max_bytes as number | null,
    ...change,
  }

  return {
    ...merged,
    max_body_bytes:      merged.max_body_bytes === settings.default_max_body_bytes ? null : merged.max_body_bytes,
    memory_budget_bytes: merged.memory_budget_bytes === DEFAULT_BUDGET ? null : merged.memory_budget_bytes,
    ws_max_frames:       merged.ws_max_frames === DEFAULT_WS_FRAMES ? null : merged.ws_max_frames,
    ws_max_bytes:        merged.ws_max_bytes === DEFAULT_WS_BYTES ? null : merged.ws_max_bytes,
  }
}

/**
 * A fresh capture rule: skip requests whose extension is one of a list.
 */
export function newCaptureRule(): CaptureRule {
  return { id: null, enabled: true, action: 'exclude', field: 'extension', operator: 'one_of', value: '', negate: false, note: null }
}

/**
 * Readable label for a skip reason from the counters.
 */
export function reasonLabel(reason: string): string {
  const labels: Record<string, string> = {
    out_of_scope: 'Out of scope',
    static:       'Static assets',
    excluded:     'Exclude rules',
    not_included: 'No include rule matched',
  }

  return labels[reason] ?? reason.replace(/_/g, ' ')
}

/**
 * "1 flow", "2 flows", with thousands separators.
 */
export function flowCount(count: number): string {
  return `${count.toLocaleString()} ${count === 1 ? 'flow' : 'flows'}`
}

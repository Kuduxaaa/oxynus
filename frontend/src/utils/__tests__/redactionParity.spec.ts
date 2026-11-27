import { describe, expect, it } from 'vitest'
import cases from './redaction_cases.json'
import { findSecrets, isSensitiveHeader, isSensitiveName, maskText, maskValue } from '../secrets'

interface TextCase {
  name:   string
  input:  string
  output: string
  kinds?: string[]
}

describe('shared redaction vectors (same as backend/tests/fixtures)', () => {
  it.each((cases.text as TextCase[]).map((item) => [item.name, item] as const))('text: %s', (_name, item) => {
    expect(maskText(item.input)).toBe(item.output)

    if (item.kinds) {
      expect(findSecrets(item.input).map((span) => span.kind)).toEqual(item.kinds)
    }
  })

  it.each(cases.value.map((item) => [item.input, item.output] as const))('value: %j', (input, output) => {
    expect(maskValue(input)).toBe(output)
  })

  it.each(cases.header_names.map((item) => [item.name, item.sensitive] as const))('header %s sensitive=%s', (name, sensitive) => {
    expect(isSensitiveHeader(name)).toBe(sensitive)
  })

  it.each(cases.names.map((item) => [item.name, item.sensitive] as const))('name %s sensitive=%s', (name, sensitive) => {
    expect(isSensitiveName(name)).toBe(sensitive)
  })
})

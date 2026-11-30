// @vitest-environment happy-dom

/**
 * Automated accessibility checks: components are mounted into a DOM and
 * axe-core runs over them, failing on any violation. Colour contrast is
 * left to the token contrast suite (`contrast.spec.ts`), since a DOM
 * without layout cannot compute it; everything else axe checks applies
 * (names, roles, labels, ARIA attributes, form fields, landmarks).
 */

import axe from 'axe-core'
import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PAccessSignIn from '@/components/access/PAccessSignIn.vue'
import PHistoryPresets from '@/components/proxy/history/PHistoryPresets.vue'
import PRepeaterFields from '@/components/proxy/repeater/PRepeaterFields.vue'
import PSessionProfileForm from '@/components/vaults/PSessionProfileForm.vue'
import PSequencerReport from '@/components/proxy/sequencer/PSequencerReport.vue'
import type { SequencerReport } from '@/api/types'

const mounted: VueWrapper[] = []

afterEach(() => {
  while (mounted.length) mounted.pop()?.unmount()
  document.body.innerHTML = ''
})

async function violations(component: unknown, props: Record<string, unknown> = {}): Promise<string[]> {
  const wrapper = mount(component as never, { props, attachTo: document.body })

  mounted.push(wrapper)
  await wrapper.vm.$nextTick()

  const result = await axe.run(wrapper.element as Element, { rules: { 'color-contrast': { enabled: false }, region: { enabled: false } } })

  return result.violations.map((item) => `${item.id}: ${item.nodes.map((node) => node.target.join(' ')).join(', ')}`)
}

const REPORT = {
  verdict: 'weak', summary: '12 of 200 tokens repeat.', samples: 200, duplicates: 12, min_length: 32, max_length: 32,
  alphabet: 'hex', estimated_bits: 40.5, bit_limit: 128, flows_read: null,
  positions: [{ position: 0, bits: 3.9, distinct: 16 }, { position: 1, bits: 0, distinct: 1 }],
  fips: [{ name: 'Monobit', passed: false, value: '9100', bounds: '9725 to 10275' }], fips_note: null,
  limitations: ['Statistics cannot prove tokens are unpredictable.'],
} as unknown as SequencerReport

describe('accessibility (axe)', () => {
  it('catches a real violation, so a pass means something', async () => {
    const Bad = defineComponent(() => () => h('div', [h('input', { type: 'text' }), h('button', { type: 'button' })]))

    expect((await violations(Bad)).map((line) => line.split(':')[0])).toEqual(expect.arrayContaining(['label', 'button-name']))
  })

  it('the sign-in screen has a labelled field and a named button', async () => {
    expect(await violations(PAccessSignIn)).toEqual([])
  })

  it('a Sequencer report has no violations', async () => {
    expect(await violations(PSequencerReport, { report: REPORT })).toEqual([])
  })

  it('the Repeater Fields view labels every input and button', async () => {
    const Host = defineComponent(() => {
      const raw = ref('GET /api?q=1 HTTP/1.1\r\nHost: app.test\r\n\r\n')

      return () => h(PRepeaterFields, { modelValue: raw.value, 'onUpdate:modelValue': (value: string) => (raw.value = value) })
    })

    expect(await violations(Host)).toEqual([])
  })

  it('the history presets trigger is a named button', async () => {
    expect(await violations(PHistoryPresets, { search: 'type:json', methods: new Set(), statuses: new Set() })).toEqual([])
  })

  it('the test account form labels every field', async () => {
    expect(await violations(PSessionProfileForm)).toEqual([])
  })

  it('a segmented control is a named radio group', async () => {
    const Host = defineComponent(() => {
      const value = ref<'a' | 'b'>('a')

      return () => h(PSegmented, { options: [{ value: 'a', label: 'Raw' }, { value: 'b', label: 'Fields' }], label: 'View', modelValue: value.value, 'onUpdate:modelValue': (next: 'a' | 'b') => (value.value = next) })
    })

    expect(await violations(Host)).toEqual([])
  })
})

// @vitest-environment happy-dom

import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import PFindingRemediation from '@/components/findings/PFindingRemediation.vue'
import type { Finding } from '@/types'
import { acceptanceLimit, isoDay } from '@/utils/remediation'

function finding(fields: Partial<Finding>): Finding {
  return { id: 3, title: 'Weak TLS', remediation_due: null, overdue: false, risk_accepted: false, risk_accepted_until: null, ...fields } as Finding
}

const state = { patch: async () => true } as never

describe('remediation block', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('marks an overdue finding and offers to accept its risk', async () => {
    const wrapper = mount(PFindingRemediation, { props: { finding: finding({ remediation_due: '2026-01-01', overdue: true }), state } })

    expect(wrapper.text()).toContain('Overdue')

    await wrapper.findAll('button').find((button) => button.text() === 'Accept risk…')!.trigger('click')

    const submit = wrapper.find('button[type="submit"]')

    expect(submit.attributes('disabled')).toBeDefined()
  })

  it('shows an acceptance in force with who, until when and why', () => {
    const wrapper = mount(PFindingRemediation, {
      props: { finding: finding({ risk_accepted: true, risk_accepted_until: '2027-03-01', risk_accepted_by: 'CISO', risk_accepted_reason: 'Isolated legacy host.' }), state },
    })

    expect(wrapper.text()).toContain('Risk accepted until 2027-03-01 by CISO')
    expect(wrapper.text()).toContain('Isolated legacy host.')
    expect(wrapper.text()).toContain('Revoke')
    expect(wrapper.text()).not.toContain('Accept risk…')
  })

  it('bounds the acceptance to a year from today', () => {
    expect(isoDay(1, new Date(2026, 0, 31))).toBe('2026-02-01')
    expect(acceptanceLimit(new Date(2026, 0, 1))).toBe('2027-01-01')
  })
})

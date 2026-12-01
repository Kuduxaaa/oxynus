// @vitest-environment happy-dom

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { AuditIntegrity } from '@/api/connectionsTypes'

let answer: AuditIntegrity

vi.mock('@/api/resources', () => ({
  connectionsApi: {
    auditIntegrity: async () => answer,
    sealAudit: async () => ({ ...answer, unsealed_rows: 0 }),
  },
}))

const { default: PAuditIntegrity } = await import('@/components/settings/connections/PAuditIntegrity.vue')

describe('audit integrity', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('shows a verified trail, the rows waiting and the head hash', async () => {
    answer = { ok: true, seals: 3, sealed_rows: 1200, unsealed_rows: 4, head_hash: 'ab'.repeat(32), anchor: '0'.repeat(64), broken: null }

    const wrapper = mount(PAuditIntegrity)

    await flushPromises()

    expect(wrapper.text()).toContain('1,200 sealed rows match')
    expect(wrapper.text()).toContain('4 newer rows')
    expect(wrapper.text()).toContain('abababababababab')
    expect(wrapper.find('a').attributes('href')).toContain('/connections/activity/export')
  })

  it('names the block that does not verify', async () => {
    answer = { ok: false, seals: 3, sealed_rows: 400, unsealed_rows: 0, head_hash: 'cd'.repeat(32), anchor: '0'.repeat(64), broken: { seal: 2, from_id: 400, to_id: 800, reason: 'a sealed row was changed' } }

    const wrapper = mount(PAuditIntegrity)

    await flushPromises()

    expect(wrapper.find('[role="alert"]').text()).toContain('a sealed row was changed (rows 401 to 800)')
    expect(wrapper.find('section').attributes('data-ok')).toBe('false')
  })
})

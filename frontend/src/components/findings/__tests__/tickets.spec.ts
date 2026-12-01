// @vitest-environment happy-dom

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Finding } from '@/types'
import { syncs } from '@/utils/trackers'

const sent: unknown[] = []

vi.mock('@/api/resources', () => ({
  trackersApi: {
    list: async () => [{ id: 2, name: 'Web', kind: 'github', base_url: 'https://api.github.com', project: 'acme/web', account: null, issue_type: null, labels: [], token_hint: '1234', created_at: '' }],
    tickets: async () => (sent.length ? [{ id: 9, finding_id: 3, tracker_id: 2, tracker_kind: 'github', key: '#12', url: 'https://github.com/acme/web/issues/12', closed: false, synced_at: null, created_at: '' }] : []),
    draft: async () => ({ tracker_id: 2, title: '[HIGH] Open redirect', body: 'Masked ••••••••', labels: ['security', 'severity:high'] }),
    createTicket: async (_vault: number, _finding: number, draft: unknown) => {
      sent.push(draft)

      return { id: 9, key: '#12' }
    },
  },
}))

const { default: PFindingTickets } = await import('@/components/findings/PFindingTickets.vue')
const { useVaultsStore } = await import('@/stores/vaults')

describe('finding tickets', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    useVaultsStore().activeId = 1
    sent.splice(0)
  })

  it('drafts a ticket for review and creates it only on confirm', async () => {
    const wrapper = mount(PFindingTickets, { props: { finding: { id: 3, title: 'Open redirect' } as Finding } })

    await flushPromises()
    await wrapper.findAll('button').find((button) => button.text() === 'Create ticket…')!.trigger('click')
    await flushPromises()

    expect(wrapper.find('textarea').element.value).toBe('Masked ••••••••')
    expect(sent).toEqual([])

    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(sent).toEqual([{ tracker_id: 2, title: '[HIGH] Open redirect', body: 'Masked ••••••••', labels: ['security', 'severity:high'] }])
    expect(wrapper.text()).toContain('GitHub #12')
    expect(wrapper.text()).toContain('Sync')
  })

  it('syncs only GitHub and GitLab', () => {
    expect([syncs('github'), syncs('gitlab'), syncs('jira'), syncs('linear')]).toEqual([true, true, false, false])
  })
})

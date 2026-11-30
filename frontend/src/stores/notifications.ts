/**
 * In-app notifications (`docs/guides/notifications.md`): the unread
 * count for the rail, the list for its popover, and marking read. Kept
 * current from `notification.updated` events; nothing is cached in
 * localStorage.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { notificationsApi } from '@/api/resources'
import type { AppNotification } from '@/api/types'
import { realtime } from '@/api/realtime'

export const useNotificationsStore = defineStore('notifications', () => {
  const items = ref<AppNotification[]>([])
  const unread = ref<number>(0)
  const loading = ref<boolean>(false)

  async function count(): Promise<void> {
    unread.value = (await notificationsApi.unreadCount().catch(() => ({ unread: unread.value }))).unread
  }

  async function load(): Promise<void> {
    loading.value = true

    try {
      items.value = await notificationsApi.list()
      await count()
    } finally {
      loading.value = false
    }
  }

  async function markRead(ids?: number[]): Promise<void> {
    await notificationsApi.markRead(ids)

    const moment = new Date().toISOString()

    items.value = items.value.map((item) => (!ids || ids.includes(item.id)) && !item.read_at ? { ...item, read_at: moment } : item)
    await count()
  }

  realtime.on('notification.updated', () => void count())
  void count()

  return { items, unread, loading, load, count, markRead }
})

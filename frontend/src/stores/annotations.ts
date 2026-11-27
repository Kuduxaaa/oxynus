/**
 * Research annotations of the active vault: its tags and saved history
 * views, and the bookmark, tag and note changes made from the interface.
 *
 * The backend owns every value. Changes go through the API, and the
 * realtime events (`tag.updated`, `annotation.updated`, `view.updated`)
 * keep the tag list, the views and the history rows in sync, including
 * changes made by agents over MCP or in another window.
 */

import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { realtime } from '@/api/realtime'
import { annotationsApi } from '@/api/resources'
import type { AnnotationEvent, SavedView, SavedViewInput, Tag, TagColor } from '@/api/annotationTypes'
import { useHistoryStore } from './history'
import { useProxyStore } from './proxy'
import { useVaultsStore } from './vaults'

export const useAnnotationsStore = defineStore('annotations', () => {
  const vaults = useVaultsStore()
  const history = useHistoryStore()
  const proxy = useProxyStore()

  const tags = ref<Tag[]>([])
  const views = ref<SavedView[]>([])

  const tagById = computed(() => new Map(tags.value.map((tag) => [tag.id, tag])))
  const pinnedViews = computed<SavedView[]>(() => views.value.filter((view) => view.pinned))
  const otherViews = computed<SavedView[]>(() => views.value.filter((view) => !view.pinned))

  function vaultId(): number {
    if (vaults.activeId === null) {
      throw new Error('Open a vault first')
    }

    return vaults.activeId
  }

  async function load(): Promise<void> {
    const id = vaults.activeId

    tags.value = []
    views.value = []

    if (id === null) {
      return
    }

    const [tagList, viewList] = await Promise.all([annotationsApi.tags(id), annotationsApi.views(id)])

    if (vaults.activeId === id) {
      tags.value = tagList
      views.value = viewList
    }
  }

  function upsertTag(tag: Tag): void {
    const index = tags.value.findIndex((item) => item.id === tag.id)

    if (index >= 0) {
      tags.value.splice(index, 1, tag)
    } else {
      tags.value.push(tag)
    }

    tags.value.sort((a, b) => a.name.localeCompare(b.name))
  }

  function upsertView(view: SavedView): void {
    const index = views.value.findIndex((item) => item.id === view.id)

    if (index >= 0) {
      views.value.splice(index, 1, view)
    } else {
      views.value.push(view)
    }

    views.value.sort((a, b) => Number(b.pinned) - Number(a.pinned) || a.name.localeCompare(b.name))
  }

  async function createTag(name: string, color: TagColor): Promise<Tag> {
    const tag = await annotationsApi.createTag(vaultId(), { name, color })

    upsertTag(tag)

    return tag
  }

  function dropTag(id: number): void {
    tags.value = tags.value.filter((tag) => tag.id !== id)

    for (const row of [...proxy.items, ...history.rows]) {
      if (row.tag_ids.includes(id)) {
        row.tag_ids = row.tag_ids.filter((tagId) => tagId !== id)
      }
    }
  }

  /**
   * Set the bookmark of flows; one call for one or many.
   */
  async function bookmark(ids: number[], value: boolean): Promise<void> {
    const result = await annotationsApi.batch(vaultId(), { kind: 'flow', ids, bookmarked: value })

    result.annotations.forEach((item) => history.patch(item.object_id, { bookmarked: item.bookmarked, tag_ids: item.tag_ids }))
  }

  /**
   * Add or remove tags on flows; one call for one or many.
   */
  async function retag(ids: number[], add: number[], remove: number[]): Promise<void> {
    const result = await annotationsApi.batch(vaultId(), { kind: 'flow', ids, add_tag_ids: add, remove_tag_ids: remove })

    result.annotations.forEach((item) => history.patch(item.object_id, { bookmarked: item.bookmarked, tag_ids: item.tag_ids }))
    await refreshTags()
  }

  async function saveNote(flowId: number, note: string): Promise<void> {
    const saved = await annotationsApi.set(vaultId(), 'flow', flowId, { note: note.trim() ? note : null })

    if (proxy.detail?.id === flowId) {
      proxy.detail.note = saved.note
    }
  }

  async function refreshTags(): Promise<void> {
    if (vaults.activeId !== null) {
      tags.value = await annotationsApi.tags(vaults.activeId)
    }
  }

  async function createView(input: SavedViewInput): Promise<SavedView> {
    const view = await annotationsApi.createView(vaultId(), input)

    upsertView(view)

    return view
  }

  async function updateView(id: number, input: SavedViewInput): Promise<void> {
    upsertView(await annotationsApi.updateView(vaultId(), id, input))
  }

  async function deleteView(id: number): Promise<void> {
    await annotationsApi.deleteView(vaultId(), id)
    views.value = views.value.filter((view) => view.id !== id)
  }

  realtime.on('annotation.updated', (message) => {
    const data = message.data as AnnotationEvent

    if (message.vault_id !== vaults.activeId || data.kind !== 'flow') {
      return
    }

    data.annotations.forEach((item) => history.patch(item.object_id, { bookmarked: item.bookmarked, tag_ids: item.tag_ids }))
    void refreshTags()
  })

  realtime.on('tag.updated', (message) => {
    const data = message.data as { action: string; tag: Tag }

    if (message.vault_id !== vaults.activeId) {
      return
    }

    if (data.action === 'deleted') {
      dropTag(data.tag.id)
    } else {
      upsertTag(data.tag)
    }
  })

  realtime.on('view.updated', (message) => {
    const data = message.data as { action: string; view: SavedView }

    if (message.vault_id !== vaults.activeId) {
      return
    }

    if (data.action === 'deleted') {
      views.value = views.value.filter((view) => view.id !== data.view.id)
    } else {
      upsertView(data.view)
    }
  })

  realtime.on('reconnected', () => void load())

  watch(() => vaults.activeId, () => void load().catch(() => undefined), { immediate: true })

  return {
    tags,
    views,
    tagById,
    pinnedViews,
    otherViews,
    load,
    createTag,
    bookmark,
    retag,
    saveNote,
    createView,
    updateView,
    deleteView,
  }
})

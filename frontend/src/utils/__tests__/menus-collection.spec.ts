import { describe, expect, it } from 'vitest'
import type { CollectionItem } from '@/api/collectionTypes'
import { collectionItemMenu, requestCollectionMenu } from '../menus/collection'
import { menuIds } from '../menus/types'

function item(position: number): CollectionItem {
  return { id: position + 1, collection_id: 1, position, name: 'Me', raw: 'GET / HTTP/1.1', scheme: 'https' } as CollectionItem
}

describe('request collection menus', () => {
  it('offers rename, export and a confirmed delete for a collection', () => {
    const items = requestCollectionMenu()

    expect(menuIds(items)).toEqual(['rename', 'export', 'delete'])
    expect(items.find((entry) => entry.id === 'delete')).toMatchObject({ danger: true, handoff: true })
  })

  it('opens a definition first and only moves it where it can go', () => {
    const first = collectionItemMenu(item(0), 3)
    const last = collectionItemMenu(item(2), 3)

    expect(menuIds(first)).toEqual(['open', 'rename', 'up', 'down', 'copy', 'remove'])
    expect(first.find((entry) => entry.id === 'up')?.disabled).toBe(true)
    expect(first.find((entry) => entry.id === 'down')?.disabled).toBe(false)
    expect(last.find((entry) => entry.id === 'down')?.disabled).toBe(true)
  })
})

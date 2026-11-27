import { describe, expect, it } from 'vitest'
import { matchSlash, slashQueryAt } from '../notes/live/commands'
import { findLanguage } from '../notes/live/highlight'

describe('slashQueryAt', () => {
  it('finds a command typed at the start of a line', () => {
    expect(slashQueryAt('/', 1)).toEqual({ offset: 0, query: '' })
    expect(slashQueryAt('  /cod', 6)).toEqual({ offset: 2, query: 'cod' })
  })

  it('ignores slashes inside text and URLs', () => {
    expect(slashQueryAt('see /api/login', 14)).toBeNull()
    expect(slashQueryAt('https://x.test/a', 16)).toBeNull()
  })
})

describe('matchSlash', () => {
  it('filters by label and keywords', () => {
    expect(matchSlash('code').map((command) => command.id)).toEqual(['code'])
    expect(matchSlash('todo').map((command) => command.id)).toEqual(['task'])
    expect(matchSlash('').length).toBeGreaterThan(8)
  })
})

describe('findLanguage', () => {
  it('knows common fence names and aliases', () => {
    expect(findLanguage('js')?.name).toBe('JavaScript')
    expect(findLanguage('python')?.name).toBe('Python')
    expect(findLanguage('')).toBeNull()
    expect(findLanguage('not-a-language')).toBeNull()
  })
})

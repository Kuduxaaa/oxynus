import { describe, expect, it } from 'vitest'
import { blankStep, flowIds, fromDraft, parseHeaders, recipeOf, toDraft } from '@/utils/loginRecipe'

describe('login recipe editor helpers', () => {
  it('reads header lines and round-trips a step', () => {
    expect(parseHeaders('Content-Type: application/json\n\nbroken\nX-A: b: c')).toEqual([['Content-Type', 'application/json'], ['X-A', 'b: c']])

    const step = { name: 'Sign in', method: 'POST' as const, url: 'https://app.test/login', headers: [['Accept', '*/*']] as [string, string][], body: 'u={{username}}', extract: [{ name: 'token', source: 'json' as const, expr: 'data.token' }], expect_status: 200 }

    expect(fromDraft(toDraft(step))).toEqual(step)
  })

  it('drops empty rules and reads refresh and request ids', () => {
    const draft = { ...blankStep(), url: 'https://app.test/', extract: [{ name: '', source: 'header' as const, expr: 'x' }], expect_status: '' }
    const recipe = recipeOf([draft], [{ name: 'Authorization', template: 'Bearer {{token}}' }, { name: '', template: '' }], 'off')

    expect(recipe.steps[0].extract).toEqual([])
    expect(recipe.steps[0].expect_status).toBeNull()
    expect(recipe.apply).toHaveLength(1)
    expect(recipe.refresh_minutes).toBeNull()
    expect(recipeOf([draft], [], '30').refresh_minutes).toBe(30)
    expect(flowIds('#12, 13 #14')).toEqual([12, 13, 14])
  })
})

import { describe, expect, it } from 'vitest'
import type { DirectiveBinding } from 'vue'
import { vOverflowTitle } from '../overflowTitle'

interface FakeElement {
  scrollWidth:  number
  clientWidth:  number
  scrollHeight: number
  clientHeight: number
  textContent:  string
  title:        string
  enter:        () => void
  addEventListener:    (type: string, fn: () => void) => void
  removeEventListener: (type: string, fn: () => void) => void
  removeAttribute:     (name: string) => void
}

/**
 * A stand-in for an element: just the box metrics, the title and the
 * listener plumbing the directive touches.
 */
function element(scrollWidth: number, clientWidth: number, text = 'A long signature name'): FakeElement {
  const el: FakeElement = {
    scrollWidth,
    clientWidth,
    scrollHeight: 20,
    clientHeight: 20,
    textContent:  text,
    title:        '',
    enter:        () => undefined,
    addEventListener(_type, fn) {
      el.enter = () => fn.call(el)
    },
    removeEventListener() {
      el.enter = () => undefined
    },
    removeAttribute() {
      el.title = ''
    },
  }

  return el
}

function bind(el: FakeElement, value?: string): void {
  const binding = { value } as DirectiveBinding<string | undefined>
  ;(vOverflowTitle.mounted as (el: unknown, binding: unknown) => void)(el, binding)
}

describe('vOverflowTitle', () => {
  it('titles a clipped element with its text on pointer enter', () => {
    const el = element(240, 180)
    bind(el)
    el.enter()
    expect(el.title).toBe('A long signature name')
  })

  it('leaves an element that fits without a title', () => {
    const el = element(120, 180)
    bind(el)
    el.enter()
    expect(el.title).toBe('')
  })

  it('prefers the bound text and clears it once the element fits again', () => {
    const el = element(240, 180)
    bind(el, 'Full label')
    el.enter()
    expect(el.title).toBe('Full label')
    el.clientWidth = 300
    el.enter()
    expect(el.title).toBe('')
  })
})

/**
 * The label of the form field a control sits in (`PFormField`), so the
 * input atoms name themselves by it (`aria-labelledby`) without every
 * caller wiring ids by hand.
 */

import { inject, provide, useId, type InjectionKey } from 'vue'

const FIELD_LABEL: InjectionKey<string> = Symbol('field-label')

/**
 * Give a field's label an id and offer it to the controls inside.
 */
export function provideFieldLabel(): string {
  const id = `p-field-${useId()}`

  provide(FIELD_LABEL, id)

  return id
}

/**
 * The id of the enclosing field's label, if any.
 */
export function useFieldLabel(): string | undefined {
  return inject(FIELD_LABEL, undefined)
}

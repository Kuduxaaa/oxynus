/**
 * Keyboard access to right-click menus: Shift+F10 or the menu key on a
 * focused row opens its context menu at the row, the way a right click
 * would (the browser's own event would open it at the window corner).
 */

/**
 * Whether the key asks for the context menu.
 */
export function isMenuKey(event: KeyboardEvent): boolean {
  return event.key === 'ContextMenu' || (event.key === 'F10' && event.shiftKey)
}

/**
 * Open the context menu of `element`, next to its start.
 */
export function openMenuAt(element: Element): void {
  const box = element.getBoundingClientRect()

  element.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: box.left + 24, clientY: box.top + box.height / 2 }))
}

/**
 * Keydown handler for a row: opens its menu on Shift+F10 or the menu key,
 * once, when another handler on the row has not done it already.
 */
export function onMenuKey(event: KeyboardEvent): void {
  if (isMenuKey(event) && !event.defaultPrevented && event.currentTarget instanceof Element) {
    event.preventDefault()
    openMenuAt(event.currentTarget)
  }
}

/**
 * Keyboard access to a row's right-click menu: Shift+F10 or the menu key
 * on the focused row opens it at the row, the way a right click would.
 */

/**
 * Open the context menu of `target` when the key asks for it.
 */
export function openContextMenu(event: KeyboardEvent, target: HTMLElement | null): void {
  if (!target || !(event.key === 'ContextMenu' || (event.key === 'F10' && event.shiftKey))) {
    return
  }

  event.preventDefault()

  const box = target.getBoundingClientRect()

  target.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: box.left + 32, clientY: box.top + box.height / 2 }))
}

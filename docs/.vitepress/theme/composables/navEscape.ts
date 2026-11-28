import { onBeforeUnmount, onMounted } from 'vue'

/**
 * Escape closes the mobile menu.
 *
 * The default theme closes the sidebar drawer on Escape but not the
 * full-screen navigation menu (VPNavScreen). This presses the open
 * hamburger instead of reaching into the theme's state, so the theme's
 * own close path runs (scroll lock released, icon reset), then returns
 * focus to the hamburger for keyboard users.
 */
export function useNavEscape(): void {
  /**
   * Close the open mobile menu on Escape.
   *
   * @param event Keyboard event from the document.
   */
  const onKeydown = (event: KeyboardEvent): void => {
    if (event.key !== 'Escape') {
      return
    }

    const hamburger = document.querySelector<HTMLButtonElement>('.VPNavBarHamburger.active')

    if (!hamburger) {
      return
    }

    hamburger.click()
    hamburger.focus()
  }

  onMounted(() => document.addEventListener('keydown', onKeydown))
  onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))
}

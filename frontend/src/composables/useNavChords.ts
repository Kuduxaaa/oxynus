/**
 * The "G then letter" page shortcuts (G P opens Proxy, G B Programs…),
 * listened to on the window while the shell is mounted. They never fire
 * from a text field or with a modifier held.
 */

import { onBeforeUnmount, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { isKey } from '@/utils/keys'
import { PLANNED, PRIMARY, SETTINGS } from '@/utils/navItems'

const CHORD_MS = 900

/**
 * Whether a key event comes from a text field, where single-key
 * shortcuts must not fire.
 */
function isTyping(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null

  return Boolean(element && (element.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(element.tagName)))
}

export function useNavChords(): void {
  const router = useRouter()

  let chordUntil = 0

  function onKeydown(event: KeyboardEvent): void {
    if (event.metaKey || event.ctrlKey || event.altKey || isTyping(event.target)) {
      return
    }

    if (Date.now() < chordUntil) {
      chordUntil = 0

      const item = [...PRIMARY, ...PLANNED, SETTINGS].find((nav) => nav.shortcut.toLowerCase().startsWith('g ') && isKey(event, nav.shortcut.slice(2)))

      if (item) {
        event.preventDefault()
        void router.push(item.path)
      }

      return
    }

    if (isKey(event, 'g')) {
      chordUntil = Date.now() + CHORD_MS
    }
  }

  onMounted(() => window.addEventListener('keydown', onKeydown))
  onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
}

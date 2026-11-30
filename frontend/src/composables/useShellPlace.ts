/**
 * Where the shell is: Home (the modules shared across vaults, and
 * Settings) or inside the active vault, and the page last opened on
 * each side, so switching between Home and a vault returns to it.
 */

import { computed, ref, watch, type ComputedRef, type Ref } from 'vue'
import { useRoute } from 'vue-router'
import { isHomeView } from '@/utils/navItems'

const lastVaultPath = ref<string>('/')
const lastHomePath = ref<string>('/programs')

let tracking = false

export interface ShellPlace {
  view:          ComputedRef<string>
  home:          ComputedRef<boolean>
  lastVaultPath: Ref<string>
  lastHomePath:  Ref<string>
}

export function useShellPlace(): ShellPlace {
  const route = useRoute()

  const view = computed<string>(() => {
    const segment = route.path.split('/')[1] ?? ''

    return segment === '' ? 'vaults' : segment
  })

  const home = computed<boolean>(() => isHomeView(view.value))

  if (!tracking) {
    tracking = true

    watch(
      () => route.fullPath,
      (path) => {
        if (!route.matched.length || path.startsWith('/settings')) {
          return
        }

        if (isHomeView(view.value)) {
          lastHomePath.value = path
        } else {
          lastVaultPath.value = path
        }
      },
      { immediate: true },
    )
  }

  return { view, home, lastVaultPath, lastHomePath }
}

/**
 * Shared panels whose state several components read and change: the
 * sidebar is resized from its own edge and toggled from the rail and the
 * Ctrl+B shortcut, so all of them must use the same instance.
 */

import { useResizable, type Resizable } from './useResizable'

let sidebar: Resizable | null = null

/**
 * The sidebar between the navigation rail and the workspace sheet.
 */
export function useSidebarPanel(): Resizable {
  sidebar ??= useResizable('sidebar', { initial: 260, min: 210, max: 420, collapsible: true })

  return sidebar
}

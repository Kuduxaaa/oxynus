/**
 * Build a body download link that states the user's choice: masked
 * (`reveal=false`) or as captured (`reveal=true`). The backend applies
 * the export policy to it.
 */
export function downloadHref(url: string, reveal: boolean): string {
  const [path = '', query = ''] = url.split('?', 2)
  const params = new URLSearchParams(query)

  params.set('reveal', String(reveal))

  return `${path}?${params.toString()}`
}

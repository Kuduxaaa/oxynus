import type { HeadConfig } from 'vitepress'

/**
 * Document head: icons, theme colour and preloads for the two faces that
 * render above the fold. Paths are prefixed with the site base.
 *
 * @param base Site base path, for example `/phantom-framework/`.
 */
export function head(base: string): HeadConfig[] {
  const preload = (file: string): HeadConfig => [
    'link',
    { rel: 'preload', href: `${base}fonts/${file}`, as: 'font', type: 'font/woff2', crossorigin: '' },
  ]

  return [
    ['link', { rel: 'icon', href: `${base}favicon.svg`, type: 'image/svg+xml' }],
    ['link', { rel: 'icon', href: `${base}favicon.ico`, sizes: 'any' }],
    ['link', { rel: 'apple-touch-icon', href: `${base}apple-touch-icon.png` }],
    ['meta', { name: 'theme-color', content: '#000000' }],
    ['meta', { name: 'color-scheme', content: 'dark' }],
    ['meta', { property: 'og:site_name', content: 'Phantom Framework' }],
    preload('plus-jakarta-sans-latin-400-normal.woff2'),
    preload('syne-latin-700-normal.woff2'),
  ]
}

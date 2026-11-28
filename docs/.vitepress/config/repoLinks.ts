import { existsSync, statSync } from 'node:fs'
import { posix, relative, resolve } from 'node:path'

import type { MarkdownRenderer } from 'vitepress'

/**
 * Options for {@link repoLinks}.
 */
export interface RepoLinkOptions {
  /** Absolute path of the docs/ source root. */
  srcDir     : string
  /** Repository URL, for example `https://github.com/owner/name`. */
  repository : string
  /** Branch the links point at. */
  branch     : string
  /** Source root relative to the repository root. */
  docsPath   : string
}

const pageExtension = /\.(md|html)$/i
const scheme        = /^[a-z][a-z0-9+.-]*:/i

/**
 * Point relative links that cannot become site pages at the repository.
 *
 * Documents link to files that are not pages: sources such as
 * `examples/bridge_client.py`, folders without an index such as
 * `roadmap/`, and files outside docs/ such as `../ROADMAP.md`. On the site
 * those would 404, so they are rewritten to GitHub `blob` or `tree` URLs.
 * Links resolve against the source file (`env.realPath`), not the
 * published `en/…` path. Only targets that exist on disk are rewritten;
 * a missing target is left alone so the VitePress dead link check still
 * reports it.
 *
 * @param md      Markdown renderer from `markdown.config`.
 * @param options Source root and repository coordinates.
 */
export function repoLinks(md: MarkdownRenderer, options: RepoLinkOptions): void {
  const linkOpen = md.renderer.rules.link_open

  md.renderer.rules.link_open = (tokens, idx, renderOptions, env, self) => {
    const token = tokens[idx]
    const href  = token.attrGet('href')

    const source = env?.realPath ? relative(options.srcDir, env.realPath).replace(/\\/g, '/') : env?.relativePath

    if (href && source) {
      const target = repositoryTarget(href, source, options)

      if (target) {
        token.attrSet('href', target)
      }
    }

    return linkOpen
      ? linkOpen(tokens, idx, renderOptions, env, self)
      : self.renderToken(tokens, idx, renderOptions)
  }
}

/**
 * The GitHub URL for a relative link that is not a site page, or null.
 *
 * @param href         Link as written in Markdown.
 * @param relativePath Page path relative to the source root.
 * @param options      Source root and repository coordinates.
 */
function repositoryTarget(href: string, relativePath: string, options: RepoLinkOptions): string | null {
  if (href.startsWith('#') || href.startsWith('/') || scheme.test(href)) {
    return null
  }

  const [path, hash = ''] = href.split('#', 2)
  const fromRoot          = posix.normalize(posix.join(posix.dirname(relativePath), path))
  const repoPath          = posix.normalize(posix.join(options.docsPath, fromRoot))
  const absolute          = resolve(options.srcDir, fromRoot)
  const outside           = fromRoot.startsWith('../')

  if (!existsSync(absolute) || repoPath.startsWith('../')) {
    return null
  }

  const isFolder = statSync(absolute).isDirectory()

  if (isFolder && !outside && existsSync(resolve(absolute, 'index.md'))) {
    return null
  }

  if (!isFolder && !outside && pageExtension.test(path)) {
    return null
  }

  const kind   = isFolder ? 'tree' : 'blob'
  const anchor = hash ? `#${hash}` : ''

  return `${options.repository}/${kind}/${options.branch}/${repoPath.replace(/\/$/, '')}${anchor}`
}

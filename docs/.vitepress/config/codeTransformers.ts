import type { ShikiTransformer } from 'shiki'

/**
 * Languages whose lines may start with a shell prompt.
 */
export const shellLanguages = new Set([
  'sh', 'bash', 'shell', 'shellscript', 'shellsession', 'zsh', 'console',
  'powershell', 'ps1', 'pwsh', 'bat', 'cmd', 'text', 'txt', 'plaintext', '',
])

const promptPattern = /^(\s*)(\$|>|PS>)\s/

type HastNode = {
  type        : string
  value?      : string
  children?   : HastNode[]
  properties? : Record<string, unknown>
}

/**
 * Text leaves of a hast node, in document order.
 *
 * @param node Hast element or text node.
 */
function leaves(node: HastNode): HastNode[] {
  if (node.type === 'text') {
    return [node]
  }

  return (node.children ?? []).flatMap(leaves)
}

/**
 * Semantic code blocks: `<code class="language-…">` inside `<pre>`, so
 * readers and tools that do not run the page's scripts still see the
 * language.
 */
export const languageClass: ShikiTransformer = {
  name: 'kuro:language-class',

  code(node) {
    this.addClassToHast(node, `language-${this.options.lang || 'text'}`)
  },
}

/**
 * Shell prompts that never reach the clipboard: a leading `$ `, `> ` or
 * `PS> ` is cut from the line's text and shown with a CSS pseudo-element
 * from `data-prompt`, which selection and copy skip.
 */
export const shellPrompts: ShikiTransformer = {
  name: 'kuro:shell-prompts',

  line(node) {
    if (!shellLanguages.has(this.options.lang ?? '')) {
      return
    }

    const texts = leaves(node as HastNode)
    const line  = texts.map((leaf) => leaf.value ?? '').join('')
    const match = promptPattern.exec(line)

    if (!match) {
      return
    }

    let remaining = match[0].length - match[1].length
    let skip      = match[1].length

    texts.forEach((leaf) => {
      const value = leaf.value ?? ''

      if (skip >= value.length) {
        skip -= value.length

        return
      }

      const cut = Math.min(remaining, value.length - skip)

      leaf.value = value.slice(0, skip) + value.slice(skip + cut)
      remaining -= cut
      skip = 0
    })

    this.addClassToHast(node, 'has-prompt')
    node.properties['data-prompt'] = match[2]
  },
}

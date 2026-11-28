const shellBlock = /\blanguage-(sh|bash|shell|shellscript|shellsession|zsh|console|powershell|ps1|pwsh|bat|cmd|text|txt|plaintext)\b/

/**
 * Text a code block should put on the clipboard: what VitePress copies,
 * minus any leading prompt on any line. `$ ` and `PS> ` are removed in
 * every language; `> ` only in shell and plain text blocks, where it is a
 * prompt rather than syntax.
 *
 * @param block The `div.language-*` wrapper of the code block.
 */
export function copyableText(block: HTMLElement): string {
  const code  = block.querySelector('pre code') ?? block.querySelector('pre')
  const clone = code?.cloneNode(true) as HTMLElement | undefined

  if (!clone) {
    return ''
  }

  clone.querySelectorAll('.diff.remove, .vp-copy-ignore').forEach((node) => node.remove())

  const shell  = shellBlock.test(block.className) || !/\blanguage-\w/.test(block.className)
  const prompt = shell ? /^(\s*)(?:\$|PS>|>)\s/ : /^(\s*)(?:\$|PS>)\s/

  return (clone.textContent ?? '')
    .split('\n')
    .map((line) => line.replace(prompt, '$1'))
    .join('\n')
    .replace(/\n$/, '')
}

/**
 * Take over the code block copy button so prompts never reach the
 * clipboard, keeping VitePress's "copied" feedback. Runs in the capture
 * phase, before the default handler, which it then stops.
 */
export function installCopyGuard(): void {
  window.addEventListener(
    'click',
    (event) => {
      const target = event.target as HTMLElement | null
      const button = target?.closest?.('div[class*="language-"] > button.copy') as HTMLElement | null
      const block  = button?.parentElement

      if (!button || !block) {
        return
      }

      event.stopPropagation()

      navigator.clipboard
        .writeText(copyableText(block))
        .then(() => {
          button.classList.add('copied')
          window.setTimeout(() => {
            button.classList.remove('copied')
            button.blur()
          }, 2000)
        })
        .catch(() => button.blur())
    },
    { capture: true },
  )
}

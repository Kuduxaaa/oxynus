import { describe, expect, it } from 'vitest'
import { escapeHtml, noteHtmlDocument, withoutFrontMatter } from '../notes/exportHtml'
import { plainExcerpt } from '../notes/inline'

describe('noteHtmlDocument', () => {
  it('renders Markdown and never lets a note run HTML', () => {
    const html = noteHtmlDocument(
      'Plan <script>alert(1)</script>',
      '# Title\n\n**bold** <img src=x onerror=alert(1)> [x](javascript:alert(1)) [ok](https://example.com)\n\n- [x] done\n- [ ] open\n\n```\n<b>code</b>\n```',
      'Meta · exported today',
    )

    expect(html).toContain('<h1>Title</h1>')
    expect(html).toContain('<strong>bold</strong>')
    expect(html).toContain('&lt;img src=x onerror=alert(1)&gt;')
    expect(html).toContain('<a href="https://example.com" rel="noopener noreferrer nofollow">ok</a>')
    expect(html).not.toContain('href="javascript')
    expect(html).not.toMatch(/<script|<img|onerror="/i)
    expect(html).toContain('<title>Plan &lt;script&gt;alert(1)&lt;/script&gt;</title>')
    expect(html).toContain('<li class="task done">')
    expect(html).toContain('&lt;b&gt;code&lt;/b&gt;')
  })

  it('keeps the number an ordered list starts at', () => {
    const html = noteHtmlDocument('List', '1. one\n\n- aside\n\n2. two', 'Meta')

    expect(html).toContain('<ol><li>one</li></ol>')
    expect(html).toContain('<ol start="2"><li>two</li></ol>')
  })

  it('escapes every special character', () => {
    expect(escapeHtml(`<a href="x" title='y'>&</a>`)).toBe('&lt;a href=&quot;x&quot; title=&#39;y&#39;&gt;&amp;&lt;/a&gt;')
  })
})

describe('withoutFrontMatter', () => {
  it('drops the export front matter only', () => {
    expect(withoutFrontMatter('---\ntitle: "A"\ntags: []\n---\n\nBody\n')).toBe('Body\n')
    expect(withoutFrontMatter('Body without front matter')).toBe('Body without front matter')
  })
})

describe('plainExcerpt', () => {
  it('shows Markdown as plain text', () => {
    expect(plainExcerpt('# Plan\n> quote\n- [x] task\n**bold** and `code` with [[target:1]] and [[note:2|plan]]')).toBe('Plan quote task bold and code with target 1 and plan')
  })
})

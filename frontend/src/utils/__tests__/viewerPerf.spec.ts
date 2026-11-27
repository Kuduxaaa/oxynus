import { describe, expect, it } from 'vitest'
import { prettyJson, tokenizeBody } from '../httpSyntax'
import { maskPieces } from '../secrets'
import { compileFind, findMatches } from '../viewer/find'
import { foldRanges } from '../viewer/folds'
import { splitLines } from '../viewer/lines'

/**
 * A synthetic JSON document of roughly `megabytes` MB.
 */
function bigJson(megabytes: number): string {
  const items = []
  const target = megabytes * 1048576

  let size = 0
  let index = 0

  while (size < target) {
    const item = { id: index, name: `user-${index}`, email: `user${index}@example.test`, tags: ['a', 'b', 'c'], bio: 'x'.repeat(120) }

    items.push(item)
    size += JSON.stringify(item).length + 1
    index += 1
  }

  return JSON.stringify({ items })
}

describe('large bodies', () => {
  it('formats, highlights, masks, splits, folds and searches a 5 MB JSON body in bounded time', () => {
    const text = bigJson(5)
    const started = performance.now()

    const pretty = prettyJson(text) ?? text
    const masked = maskPieces(tokenizeBody(pretty, 'json')).pieces
    const lines = splitLines(masked)
    const folds = foldRanges(lines.map((line) => line.text), 'json')
    const compiled = compileFind('user-4242', { caseSensitive: false, regex: false })
    const matches = compiled && 'pattern' in compiled ? findMatches(lines, compiled.pattern) : []

    const elapsed = performance.now() - started

    console.info(`5 MB JSON: ${lines.length.toLocaleString()} lines, ${folds.size.toLocaleString()} folds, ${elapsed.toFixed(0)} ms`)

    expect(text.length).toBeGreaterThan(5 * 1048576 - 4096)
    expect(lines.length).toBeGreaterThan(100_000)
    expect(folds.size).toBeGreaterThan(20_000)
    expect(matches.length).toBeGreaterThan(0)
    expect(elapsed).toBeLessThan(15_000)
  }, 30_000)
})

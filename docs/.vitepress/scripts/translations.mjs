/**
 * Translation report for the documentation.
 *
 * Lists English pages that should have a Russian counterpart under ru/
 * and do not, Russian pages whose headings do not match the English page
 * one for one (the build copies English anchors by position), and
 * Russian pages whose English source has commits newer than the
 * translation. Design notes and the roadmap trackers are English only
 * by decision and are not reported.
 *
 * Run as a script it prints the report; with `--github` each line is a
 * GitHub Actions warning annotation. It always exits 0: a missing
 * translation is a warning, never a failed build. The docs build imports
 * `translationReport` and prints the same lines when it ends.
 */

import { execFileSync } from 'node:child_process'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const englishOnly = [/^design\//, /^roadmap\/(?!index\.md$)/, /^ru\//, /^node_modules\//, /^examples\//]

/**
 * Markdown pages under a folder, as paths relative to it.
 *
 * @param root   Folder to walk.
 * @param folder Current folder, for recursion.
 * @returns {string[]}
 */
function pages(root, folder = root) {
  return readdirSync(folder).flatMap((name) => {
    const path = join(folder, name)

    if (name.startsWith('.') || name === 'node_modules') {
      return []
    }

    if (statSync(path).isDirectory()) {
      return pages(root, path)
    }

    return name.endsWith('.md') ? [relative(root, path).split('\\').join('/')] : []
  })
}

/**
 * Heading levels of a Markdown page, outside fenced code.
 *
 * @param path Absolute file path.
 * @returns {string[]}
 */
function headings(path) {
  const levels = []
  let fence    = false

  readFileSync(path, 'utf-8').replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/, '').split(/\r?\n/).forEach((line) => {
    if (/^\s*(```|~~~)/.test(line)) {
      fence = !fence

      return
    }

    const match = !fence && /^(#{1,6})\s/.exec(line)

    if (match) {
      levels.push(match[1])
    }
  })

  return levels
}

/**
 * Unix time of the last commit touching a file, or 0 when it has none
 * (new file, or git is not available).
 *
 * @param cwd  Repository folder to run git in.
 * @param path File path relative to cwd.
 * @returns {number}
 */
function lastCommit(cwd, path) {
  try {
    return Number(execFileSync('git', ['log', '-1', '--format=%ct', '--', path], { cwd, encoding: 'utf-8' }).trim()) || 0
  } catch {
    return 0
  }
}

/**
 * The report as plain lines, grouped by kind.
 *
 * @param srcDir Absolute docs/ path.
 * @returns {{ missing: string[], structure: string[], stale: string[] }}
 */
export function translationReport(srcDir) {
  const english = pages(srcDir).filter((page) => !englishOnly.some((rule) => rule.test(page)))
  const report  = { missing: [], structure: [], stale: [] }

  english.forEach((page) => {
    const russian = join(srcDir, 'ru', page)

    if (!existsSync(russian)) {
      report.missing.push(page)

      return
    }

    const source = headings(join(srcDir, page)).join(' ')
    const target = headings(russian).join(' ')

    if (source !== target) {
      report.structure.push(`ru/${page}`)
    }

    const translated = lastCommit(srcDir, `ru/${page}`)

    if (translated && lastCommit(srcDir, page) > translated) {
      report.stale.push(`ru/${page}`)
    }
  })

  return report
}

/**
 * Human-readable lines of a report.
 *
 * @param report Result of {@link translationReport}.
 * @returns {string[]}
 */
export function reportLines(report) {
  return [
    ...report.missing.map((page) => `missing Russian page: ru/${page} (English: ${page})`),
    ...report.structure.map((page) => `headings differ from English: ${page}`),
    ...report.stale.map((page) => `English source changed after the translation: ${page}`),
  ]
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const srcDir = fileURLToPath(new URL('../..', import.meta.url))
  const lines  = reportLines(translationReport(srcDir))
  const github = process.argv.includes('--github')

  lines.forEach((line) => console.log(github ? `::warning title=Translation::${line}` : `warning: ${line}`))
  console.log(lines.length ? `${lines.length} translation warning(s)` : 'Translations are complete and in sync.')
}

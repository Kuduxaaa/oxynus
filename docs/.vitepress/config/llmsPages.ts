import type { RoadmapData, TextRun } from '../roadmap/types'

/**
 * Markdown text of task or log runs.
 *
 * @param runs Plain and code runs.
 */
function runsText(runs: TextRun[]): string {
  return runs.map((run) => (run.code ? `\`${run.text}\`` : run.text)).join('').trim()
}

/**
 * Absolute URL of a site link such as `/notes`.
 *
 * @param link    Site-relative or absolute link.
 * @param siteUrl Published site URL with a trailing slash.
 */
function absolute(link: string, siteUrl: string): string {
  return /^https?:/.test(link) ? link : `${siteUrl}${link.replace(/^\//, '')}`
}

/**
 * The home page as Markdown, from its frontmatter: hero, pillars with
 * their status, and principles.
 *
 * @param frontmatter Parsed frontmatter of docs/index.md.
 * @param siteUrl     Published site URL.
 */
export function homeMarkdown(frontmatter: Record<string, any>, siteUrl: string): string {
  const hero       = frontmatter.hero ?? {}
  const pillars    = frontmatter.pillars ?? []
  const principles = frontmatter.principles ?? []

  const lines = [
    `# ${hero.name ?? 'Phantom Framework'}`,
    '',
    `*${hero.text ?? ''}*`,
    '',
    hero.tagline ?? '',
    '',
    ...(hero.actions ?? []).map((action: { text: string, link: string }) =>
      `- [${action.text}](${absolute(action.link, siteUrl)})`),
    '',
    '## The workstation',
    '',
  ]

  pillars.forEach((pillar: { title: string, body: string, link: string, status: string, note?: string }) => {
    const status = pillar.status === 'available' ? 'Available' : (pillar.note ?? 'In progress')

    lines.push(`### ${pillar.title}`, '', `Status: ${status}.`, '', pillar.body, '', `Read more: ${absolute(pillar.link, siteUrl)}`, '')
  })

  lines.push('## Principles', '')

  principles.forEach((principle: { title: string, body: string }) => {
    lines.push(`- **${principle.title}.** ${principle.body}`)
  })

  return lines.join('\n') + '\n'
}

/**
 * The roadmap overview as Markdown: totals, a milestone table, tasks in
 * progress and recently shipped commits.
 *
 * @param roadmap Roadmap data built from docs/roadmap.
 * @param siteUrl Published site URL.
 */
export function roadmapMarkdown(roadmap: RoadmapData, siteUrl: string): string {
  const { counts } = roadmap
  const percent    = counts.total ? Math.round((counts.done / counts.total) * 100) : 0

  const lines = [
    '# Roadmap',
    '',
    `${counts.total} tasks across ${roadmap.milestones.length} milestones: ${counts.done} done (${percent}%), ${counts.progress} in progress, ${counts.planned} planned.`,
    'Done is a checked task; in progress is an open task with delivered work recorded against it; planned has nothing delivered yet.',
    '',
    '## Milestones',
    '',
    '| Milestone | Priority | Done | In progress | Planned | Total |',
    '|---|---|---|---|---|---|',
    ...roadmap.milestones.map((milestone) =>
      `| [${milestone.id} — ${milestone.name}](${absolute(milestone.link, siteUrl)}.md) | ${milestone.priority} | ${milestone.counts.done} | ${milestone.counts.progress} | ${milestone.counts.planned} | ${milestone.counts.total} |`),
    '',
    '## Now building',
    '',
  ]

  roadmap.milestones.forEach((milestone) => {
    milestone.sections.forEach((section) => {
      section.tasks
        .filter((task) => task.status === 'progress')
        .forEach((task) => {
          const commits = task.commits.map((hash) => `[\`${hash}\`](${roadmap.repository}/commit/${hash})`).join(', ')

          lines.push(`- ${milestone.id} ${section.code}: ${runsText(task.text)}${commits ? ` (${commits})` : ''}`)
        })
    })
  })

  lines.push('', '## Recently shipped', '')

  roadmap.shipped.forEach((entry) => {
    lines.push(`- [\`${entry.commit}\`](${roadmap.repository}/commit/${entry.commit}): ${runsText(entry.delivered)}`)
  })

  return lines.join('\n') + '\n'
}

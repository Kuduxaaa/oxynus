/**
 * The SKILL.md a new skill starts from: every required key, one check,
 * a core and one section, valid as it stands (`docs/skills/format.md`).
 */

export const STARTER_SKILL = `---
id: my-method
name: My method
summary: One line on what this method is for and when to use it.
category: custom
version: 0.1.0
applies_to:
  modules: [findings]
requires_grants:
  - findings.read
provenance:
  author: Me
  origin: user
  license: LicenseRef-Private
checklist:
  - id: first-check
    check: What must be true before you move on?
---

# My method

Write the method as guidance for a careful researcher: what to look at,
in which order, and what counts as proof.

## When it does not apply

Sections like this one are loaded only when an agent asks for them.
`

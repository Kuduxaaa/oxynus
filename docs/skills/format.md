# Skill format

Status: **planned** (design in [Skills Engine](../design/skills-engine.md)).

A skill is stored in Phantom's database with full version history. For
sharing, it is exported and imported as a single `SKILL.md` file: YAML
front matter followed by Markdown.

## Example

````markdown
---
id: finding-validation
name: Finding validation
summary: Confirm a suspected issue with evidence before it becomes a finding.
category: finding-validation
version: 1.2.0
applies_to:
  modules: [findings, proxy]
  objects:
    - kind: finding
      status: [new, triaging]
requires_context:
  - kind: finding
requires_grants:
  - findings.read
  - http_evidence.read
compatible_with:
  - comparer.diff
  - repeater.send
depends_on:
  - id: evidence-integrity
    version: ">=1.0"
config:
  engagement:
    type: enum
    values: [bug-bounty, pentest, audit]
    default: bug-bounty
provenance:
  author: Your Name
  origin: user
  license: LicenseRef-PCL-1.0
checklist:
  - id: reproduce
    check: Does the behaviour reproduce from a clean session?
  - id: marker
    check: Is the effect tied to a unique marker you sent?
  - id: body
    check: Does the response body differ, not only the status code?
---

# Finding validation

Short core guidance comes first. Keep it under the core budget.

## Section: Timing-based issues

Sections are loaded only when needed.
````

## Front matter

| Key | Required | Notes |
|---|---|---|
| `id` | yes | lowercase letters, digits and dashes; unique in its scope |
| `name`, `summary` | yes | summary at most 200 characters |
| `category` | yes | a built-in category or `custom` |
| `version` | yes | semantic version |
| `applies_to` | no | modules, object kinds and their states, asset technologies |
| `requires_context` | no | objects that must be open or selected |
| `requires_grants` | no | `resource.action` pairs the skill expects |
| `compatible_with` | no | Phantom capability ids the skill refers to |
| `depends_on` | no | other skills with version ranges |
| `config` | no | typed settings: `enum`, `bool`, `int`, `string` |
| `provenance` | yes | `author`, `origin`, `license`; `attribution` and `changes` when adapted from someone else's work |
| `checklist` | no | ordered `{id, check}` items |

## Body

- Markdown only. Raw HTML is shown as text.
- The part before the first `## Section:` heading is the core, loaded
  when the skill is selected. Keep it short.
- Each `## Section: <name>` heading starts a section loaded on demand.
- `[[kind:id]]` references to notes, files and other objects are resolved
  for the reader, through the reader's permissions.

## Limits

Core at most 4,000 words, each section at most 6,000, the whole skill at
most 256 KiB, at most 50 checklist items and 20 dependencies.

## Import

Imported files are validated and scanned before they are saved: the
schema, the limits, references, and instructions aimed at an agent that
try to change its rules. Anything flagged is shown for review; nothing
in a skill can run code or change permissions.

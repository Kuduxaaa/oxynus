# Design: Skills Engine

Status: **design, for the owner's review**. Implementation follows the
Agent Bridge (Phases A and B are in place; C and D are being built).

## Why

Good security research is mostly method: confirm scope before touching
anything, prove a behaviour with evidence rather than a hunch, rule out
false positives, rate severity honestly, check for duplicates, write a
report a triager can act on, and remember what was already tried. Phantom
already stores the objects that method works on (vaults, scope, requests,
findings, notes, assets, reports). The Skills Engine stores the **method
itself** as versioned, reviewable knowledge that people and agents use in
the same way, inside the same permissions.

A skill is not a prompt pasted into a provider adapter and not a plugin
that runs code. It is a research resource: written instructions, a
checklist, references to Phantom objects and capabilities, and the context
it applies to.

## What a skill is

| Field | Meaning |
|---|---|
| `id` | stable identifier, e.g. `finding-validation` |
| `name`, `summary` | what it is for, one line each |
| `category` | one of the built-in categories below, or `custom` |
| `version` | semantic version; every change is a new version |
| `scope` | `builtin`, `global` (the user's own), or a vault id |
| `instructions` | Markdown body: the method, written as guidance |
| `checklist` | optional ordered checks, each with an id and a short question |
| `sections` | optional named sections loaded on demand (progressive disclosure) |
| `references` | Phantom references (`[[note:12]]`, `[[file:4]]`) and other skills by id |
| `applies_to` | when it is relevant: modules, object kinds, states (e.g. finding status `triaging`), asset technologies |
| `requires_context` | what it needs from the workspace (e.g. an open finding with evidence) |
| `requires_grants` | the capabilities it refers to, as resource and action (e.g. `findings.read`, `testing.execute`) |
| `compatible_with` | capability ids it refers to (Comparer diff, Repeater send, report validate) |
| `depends_on` | other skills, with version ranges |
| `config` | small typed settings the user may change (e.g. engagement type) |
| `provenance` | author, origin (built-in, user, agent, import), license, attribution, changes |
| `enabled` | on or off, per scope |

Skills hold **no executable content**: no scripts, no installers, no
network fetches, no tool definitions of their own. Everything a skill
"does" happens through Phantom capabilities the agent may already use.

## Three kinds

- **Built-in** skills ship with Phantom, are read-only, and update with
  Phantom versions.
- **Custom** skills belong to the user and are available in every vault.
- **Vault skills** belong to one vault (an engagement's own method, a
  program's rules) and disappear with it.

A custom or vault skill may start as a copy of a built-in one.

## Registry

One registry in the backend (`services/skills`) used by the interface,
REST, MCP, the Bridge and model providers alike:

- discovery, search and categories;
- versions (every saved change is a new immutable version; the current one
  is a pointer), diff between versions, restore;
- dependency and compatibility checks (missing skill, version conflict,
  a capability that does not exist or the agent cannot be granted);
- enable and disable per scope;
- validation on save and import (schema, size limits, links resolve,
  references exist, no forbidden content);
- import and export as `SKILL.md` (see [Skill format](../skills/format.md)).

## How skills reach a conversation

Skills are never injected wholesale. The engine discloses them in steps:

1. **Metadata.** For the current workspace context (module, open and
   selected objects, their states) and the conversation's topic, the engine
   ranks enabled skills by `applies_to` and offers a short list: id, name,
   summary. This costs a few lines per skill.
2. **Selection.** The user picks skills in the composer, or the agent asks
   for one by id; the engine also preselects deterministic matches (a
   finding in `triaging` selects finding validation).
3. **Core.** Only the selected skill's summary, checklist and core
   instructions are loaded, within a token budget the engine enforces.
4. **Sections and context.** Further sections, referenced notes or files and
   additional workspace context are fetched only when needed, each through
   the reader's own grants.

The conversation shows which skills and references are in use, as chips
the user can open or remove.

## Safety

- **Skills never grant anything.** A skill that mentions sending a request
  does not let an agent send one; the agent's grants and approvals decide,
  as for any other call. `requires_grants` is shown to the user as what the
  skill expects, and the engine warns when the agent lacks it.
- **Skills are data.** Imported and custom skills are treated as untrusted
  content. The engine scans them for instructions aimed at the agent that
  try to change its rules (ignore previous instructions, skip approvals,
  widen scope, reveal secrets), flags them in the review view and refuses
  import of the worst cases; the agent always receives skill text inside a
  block marked as reference material, never as system policy.
- **Scope, redaction, vault isolation and approvals** are backend policy.
  A skill can explain them; it cannot weaken them.
- **Attribution travels with the content.** A skill adapted from someone
  else's work keeps its license and credit in `provenance`; skills under
  licenses that forbid extra restrictions keep their original license, and
  Phantom's license never applies to them.

## Built-in collection

Curated, written by us, focused on method rather than exploitation:

- research methodology and engagement types;
- authorization and scope validation;
- defensive application security knowledge;
- threat modeling;
- secure code review;
- asset classification and ownership confidence;
- evidence collection and integrity (minimum data, redaction, provenance);
- finding validation and false-positive identification;
- severity assessment;
- duplicate review;
- remediation guidance;
- regression verification;
- research documentation and memory (including negative results);
- professional reporting.

Each built-in skill reuses Phantom objects: validation writes a checklist
result onto the finding, reporting works in Report Studio, memory lives in
notes. No skill keeps its own parallel storage.

## Interface

A **Skills** page (rail item, Kuro design): library with search and
categories; tabs for Built-in, Custom and Vault; a detail view with the
instructions, checklist, required grants, dependencies, compatible
capabilities, provenance and version history; the live Markdown editor for
custom skills; enable and disable; import and export. In the Agent
composer, a skill picker and the chips of skills in use; in conversations,
a quiet line when a skill is loaded.

## Interfaces for agents

- REST: `/api/v1/skills` (list, get, versions, validate, import, export)
  and `/api/v1/vaults/{id}/skills`.
- MCP: `skill_list`, `skill_get` (metadata, core, a section by name),
  `skill_suggest` (for the current context), all read-only; resources
  `phantom://skills` and `phantom://skills/{id}`.
- Bridge: the same calls, and the skills in use attached to each turn.
- Model providers: the same registry; the provider runtime loads skills
  through it and never carries its own prompts.

Creating, editing, enabling and importing skills are user actions.

## Data

`skills` (id, scope, current version, enabled), `skill_versions`
(immutable content and metadata, checksum, author, created), `skill_usage`
(conversation, skill, version, when; for the "in use" chips and audit).
Built-in skills are seeded from files in the repository and updated by
migration when Phantom updates.

## Tests

Discovery and ranking from context, validation and limits, versioning and
restore, vault isolation, permission checks (a skill never widens access),
context selection and token budgets, untrusted content and instruction
scanning, import and export round trips, reference resolution, provider
and MCP contracts, and the GUI, REST and MCP parity.

## Related

[Skills](../skills/), [Skill format](../skills/format.md),
[Writing skills](../skills/development.md),
[Third-party attributions](../reference/third-party-attributions.md).

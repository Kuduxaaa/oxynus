# Skills

Status: **planned** (design in [Skills Engine](../design/skills-engine.md)).

Skills are Phantom's research method, written down. Each skill describes
how to do one part of security research well: validate a finding, rule
out a false positive, rate severity, check scope, collect evidence, write
the report. You and your agents use the same skills, inside the same
permissions.

## What a skill gives you

- **Guidance in context.** Open a finding that is still being triaged and
  Phantom suggests the validation skill; draft a report and it suggests
  the reporting skill. Nothing is forced; you choose what to use.
- **A checklist with a result.** Skills with checks record which ones
  passed on the object itself, for example on the finding, so the review
  is part of the evidence.
- **The same method for agents.** When an agent helps you, it sees the
  skills you selected, loads only what it needs, and acts only through the
  capabilities its token allows.

## Kinds of skills

| Kind | Where it lives | Who changes it |
|---|---|---|
| Built-in | ships with Phantom | updated with Phantom; copy it to customize |
| Custom | your library, every vault | you |
| Vault | one vault, e.g. a program's rules | you; removed with the vault |

## Using skills

- **Skills page.** Browse by category, read the instructions and the
  checklist, see what a skill expects (context, permissions, other skills),
  enable or disable it, and look at its history.
- **In the Agent composer.** Pick skills for the conversation; the chips
  above the composer show which are in use.
- **In conversations.** A quiet line shows when an agent loads a skill or
  one of its sections.

## What skills never do

- Run code, install anything or fetch from the network.
- Grant an agent access. A skill can mention sending a request; only the
  agent's permissions and your approvals decide whether it may.
- Override scope, redaction, vault isolation or approvals.

## Writing your own

See [Skill format](./format.md) for the file layout and
[Writing skills](./development.md) for how to write one that works well.

"""
Pure logic of the Skills Engine (`docs/design/skills-engine.md`). No I/O.

| Module | Concern |
|---|---|
| `limits` | Content limits, disclosure budgets, token estimates |
| `vocabulary` | Scopes, origins, categories, modules, object kinds, grants |
| `capabilities` | Phantom capabilities a skill may name in `compatible_with` |
| `semver` | Versions and version ranges |
| `document` | `SkillDocument`, the validated content of one version |
| `markdown` | `SKILL.md` parsing and rendering (round trip) |
| `references` | `[[kind:id]]` references and link schemes |
| `forbidden` | Active markup and executable examples |
| `scanner` | Instructions aimed at the agent that try to change its rules |
| `validation` | Everything checked before a save that needs no database |
| `disclosure` | Core and section text under a budget, wrapped as reference material |
| `ranking` | Suggestions from a workspace context |
"""

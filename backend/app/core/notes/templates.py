"""
Built-in research templates: the Markdown a new note starts from.

They follow the research lifecycle of `docs/research-framework.md`:
a journal for the day's investigation, a hypothesis to test, a
checklist, a timeline of events and a finding write-up. `{date}` is
replaced with the creation date (UTC).
"""

import enum

from dataclasses import dataclass
from datetime import datetime
from typing import Dict


class NoteTemplate(str, enum.Enum):
    """
    The built-in note templates.
    """

    JOURNAL    = 'journal'
    HYPOTHESIS = 'hypothesis'
    CHECKLIST  = 'checklist'
    TIMELINE   = 'timeline'
    FINDING    = 'finding'


@dataclass(frozen=True)
class Template:
    """
    One built-in template.

    Attributes:
        name: Template id stored on notes made from it.
        title: Default title; `{date}` is filled in.
        description: What the template is for.
        body: Markdown body; `{date}` is filled in.
    """

    name:        NoteTemplate
    title:       str
    description: str
    body:        str

    def render(self, now: datetime) -> Dict[str, str]:
        """
        The title and body of a new note made now.

        Args:
            now: Creation time.

        Returns:
            {title, body}.
        """

        date = now.strftime('%Y-%m-%d')

        return {'title': self.title.replace('{date}', date), 'body': self.body.replace('{date}', date)}


JOURNAL = '''# Investigation journal, {date}

## Goal

What am I trying to learn today?

## Log

-

## Leads

- [ ]

## Next

-
'''

HYPOTHESIS = '''# Hypothesis

**Status:** open

## Statement

If ..., then ..., because ...

## Evidence for

-

## Evidence against

-

## Test plan

- [ ]

## Result

Validated / refuted / inconclusive, and why.
'''

CHECKLIST = '''# Checklist

## Authentication

- [ ] Login, logout and session expiry
- [ ] Password reset and account recovery
- [ ] Multi-factor bypass

## Authorization

- [ ] Horizontal access between accounts (IDOR)
- [ ] Vertical access to privileged functions

## Input handling

- [ ] Injection (SQL, command, template)
- [ ] Cross-site scripting
- [ ] Server-side request forgery

## Business logic

- [ ] Race conditions and limits
- [ ] Workflow steps out of order
'''

TIMELINE = '''# Timeline

| When (UTC) | What happened | Reference |
|---|---|---|
| {date} |  |  |
'''

FINDING = '''# Finding write-up

**Severity:**
**Affected:**

## Summary

One paragraph a reader can act on.

## Steps to reproduce

1.

## Evidence

Reference requests and findings with `[[flow:<id>]]` or `[[finding:<id>]]`.

## Impact

## Remediation
'''


TEMPLATES: Dict[NoteTemplate, Template] = {
    NoteTemplate.JOURNAL:    Template(NoteTemplate.JOURNAL, 'Journal {date}', 'A dated log of one investigation session.', JOURNAL),
    NoteTemplate.HYPOTHESIS: Template(NoteTemplate.HYPOTHESIS, 'Hypothesis', 'A security problem that might exist and how to test it.', HYPOTHESIS),
    NoteTemplate.CHECKLIST:  Template(NoteTemplate.CHECKLIST, 'Checklist', 'Task list of areas to cover.', CHECKLIST),
    NoteTemplate.TIMELINE:   Template(NoteTemplate.TIMELINE, 'Timeline', 'Events in order, with references.', TIMELINE),
    NoteTemplate.FINDING:    Template(NoteTemplate.FINDING, 'Finding write-up', 'Summary, reproduction, evidence, impact, remediation.', FINDING),
}

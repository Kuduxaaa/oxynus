"""
What differs per platform when reporting (`docs/guides/programs.md`):
the sections a report draft is written in, the meaning of the platform's
report states, and where a report is submitted.

States are always kept as the platform gives them; the category here is
only for counting (accepted, duplicate, not accepted, informative or
still open), so an unknown state stays visible as `other`.
"""

from typing import Dict, List, Optional, Tuple


TEMPLATES: Dict[str, List[Tuple[str, str]]] = {
    'hackerone': [('summary', 'Summary'), ('steps', 'Steps To Reproduce'), ('evidence', 'Supporting Material/References'), ('impact', 'Impact')],
    'bugcrowd':  [('summary', 'Description'), ('steps', 'Steps to reproduce'), ('evidence', 'Proof of concept'), ('impact', 'Impact')],
}
"""
Report sections per platform, in the order its form reads; `evidence`
is where the linked requests and attached files go.
"""

DEFAULT_TEMPLATE = [('summary', 'Summary'), ('steps', 'Steps to reproduce'), ('impact', 'Impact'), ('evidence', 'Evidence')]

CATEGORIES: Dict[str, Dict[str, str]] = {
    'hackerone': {
        'new': 'open', 'pending_program_review': 'open', 'triaged': 'accepted', 'needs_more_info': 'open', 'resolved': 'accepted',
        'duplicate': 'duplicate', 'informative': 'informative', 'not_applicable': 'not_accepted', 'spam': 'not_accepted', 'retesting': 'accepted',
    },
    'bugcrowd': {
        'new': 'open', 'triaged': 'accepted', 'unresolved': 'accepted', 'resolved': 'accepted', 'informational': 'informative',
        'not_applicable': 'not_accepted', 'not_reproducible': 'not_accepted', 'out_of_scope': 'not_accepted', 'duplicate': 'duplicate',
    },
}
"""
What each platform state means for counting outcomes.
"""


def template(provider: Optional[str]) -> List[Tuple[str, str]]:
    return TEMPLATES.get(provider or '', DEFAULT_TEMPLATE)


def state_key(state: str) -> str:
    return state.strip().lower().replace('-', '_').replace(' ', '_')


def category(provider: Optional[str], state: str) -> str:
    """
    The outcome a platform state stands for, `other` when unknown.
    """

    key = state_key(state)
    known = CATEGORIES.get(provider or '', {})

    if key in known:
        return known[key]

    return 'duplicate' if 'duplicate' in key else 'other'


def submit_url(provider: Optional[str], handle: str, program_url: str) -> str:
    """
    Where a report to the program is submitted.
    """

    if provider == 'hackerone':
        return f'https://hackerone.com/{handle}/reports/new'

    return program_url

"""
Fixed bounds of the Skills Engine (`docs/skills/format.md`, "Limits").

They are constants on purpose: the backend enforces every value here,
whichever interface a skill arrives through. Going over a content limit
fails validation and stores nothing; going over a disclosure budget
shortens what an agent receives.
"""

MAX_SKILL_BYTES = 256 * 1024
"""
UTF-8 bytes of a whole skill as `SKILL.md` (256 KiB).
"""

MAX_CORE_WORDS = 4_000
"""
Words of the core instructions, loaded when the skill is selected.
"""

MAX_SECTION_WORDS = 6_000
"""
Words of one named section, loaded on demand.
"""

MAX_SECTIONS = 30

MAX_SECTION_NAME = 80

MAX_CHECKLIST = 50

MAX_CHECK_CHARS = 300

MAX_DEPENDENCIES = 20

MAX_REFERENCES = 100
"""
Distinct `[[kind:id]]` references one skill may hold.
"""

MAX_LIST_ITEMS = 30
"""
Entries of one front matter list (modules, grants, capabilities, ...).
"""

MAX_CONFIG = 20

MAX_ID_CHARS = 64

MAX_NAME_CHARS = 120

MAX_SUMMARY_CHARS = 200

MAX_TEXT_CHARS = 2_000
"""
Characters of a provenance or config text value.
"""

CHARS_PER_TOKEN = 4
"""
Characters counted as one token when budgets are estimated; the engine
never calls a tokenizer, so every provider gets the same bound.
"""

DEFAULT_BUDGET = 2_500
"""
Tokens one skill_get call returns when the caller names no budget.
"""

MIN_BUDGET = 200

MAX_BUDGET = 8_000
"""
Tokens one skill_get call may return, whatever the caller asks for.
"""

CONVERSATION_BUDGET = 24_000
"""
Tokens of skill text one conversation may receive in total; further
calls return metadata only.
"""

MAX_SUGGESTIONS = 10

MAX_SEARCH_CHARS = 200

MAX_TOPIC_CHARS = 500

MAX_CONTEXT_OBJECTS = 20


def estimate_tokens(text: str) -> int:
    """
    The token estimate of a text: characters divided by
    `CHARS_PER_TOKEN`, rounded up.

    Args:
        text: Any text.

    Returns:
        Estimated tokens, 0 for empty text.
    """

    return -(-len(text) // CHARS_PER_TOKEN)


def count_words(text: str) -> int:
    """
    Words of a text, split on whitespace.
    """

    return len(text.split())

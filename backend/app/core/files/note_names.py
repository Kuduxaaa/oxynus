"""
File names for notes that were written in Notes (`docs/files/markdown-notes.md`).

A note title is free text; a file name is held to the rules of `names`.
The name a note's file gets is its title made safe (characters names
refuse become spaces, trailing dots and spaces go, a reserved device
name gets an underscore) with `.md` added, cut to fit 255 bytes, and made
unique in its folder with ` (2)`, ` (3)`… The note keeps its title:
the name is chosen once, and after that each changes on its own.
"""

import re
import unicodedata

from typing import Set

from app.core.files.limits import MAX_NAME_BYTES
from app.core.files.names import FORBIDDEN_CATEGORIES, FORBIDDEN_CHARACTERS, RESERVED_STEMS, clean_name, name_key


SUFFIX = '.md'

SPACES = re.compile(r'\s+')

SUFFIX_ROOM = len(' (99999)'.encode('utf-8')) + len(SUFFIX)


def fit(text: str, limit: int) -> str:
    """
    Text cut to at most `limit` bytes of UTF-8, never inside a character.
    """

    data = text.encode('utf-8')[:limit]

    return data.decode('utf-8', errors='ignore')


def safe_stem(title: str) -> str:
    """
    A title as the stem of a file name.

    Args:
        title: Note title.

    Returns:
        A stem every filesystem accepts; `Untitled` when nothing is left.
    """

    text = unicodedata.normalize('NFC', title)
    kept = ''.join(
        ' ' if character in FORBIDDEN_CHARACTERS or unicodedata.category(character) in FORBIDDEN_CATEGORIES else character
        for character in text
    )

    stem = fit(SPACES.sub(' ', kept).strip(), MAX_NAME_BYTES - SUFFIX_ROOM).rstrip(' .')

    if not stem:
        return 'Untitled'

    if stem.split('.', 1)[0].rstrip().lower() in RESERVED_STEMS:
        stem = f'{stem}_'

    return stem


def note_file_name(title: str, taken: Set[str]) -> str:
    """
    The name of a note's file in a folder.

    Args:
        title: Note title.
        taken: Name keys (`name_key`) already used in the folder.

    Returns:
        `<title>.md`, or `<title> (n).md` for the first free n.
    """

    stem = safe_stem(title)
    name = f'{stem}{SUFFIX}'
    number = 2

    while name_key(name) in taken:
        name = f'{stem} ({number}){SUFFIX}'
        number += 1

    return clean_name(name)

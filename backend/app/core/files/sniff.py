"""
What a file is, read from its first bytes rather than trusted from its
name.

The extension says what a file claims to be; the leading bytes say what
it is. `classify` combines both into a MIME type, a kind (which viewer
fits), flags and a quarantine decision:

- `executable`: native programs and installers (ELF, PE, Mach-O,
  WebAssembly, or an executable extension). These are quarantined: kept
  and listed, never previewed as text, never sent to agents, downloaded
  only with an explicit acknowledgement.
- `script`: shell, PowerShell, batch and other scripts (an extension or a
  `#!` line). Stored and readable as text; Phantom never runs anything.
- `active_content`: HTML, SVG and XHTML. Shown as source; downloads carry
  a sandboxing content security policy.
- `mime_mismatch`: the bytes contradict the extension (a `.png` holding
  an ELF binary, a `.txt` holding binary data).
"""

import codecs

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.core.files.names import extension


TEXT_KINDS = frozenset({'markdown', 'text'})
"""
Kinds whose content is UTF-8 text: readable by agents, editable.
"""

INLINE_MIMES = frozenset({'image/png', 'image/jpeg', 'image/gif', 'image/webp', 'application/pdf'})
"""
Types served inline for previews, and only when the bytes prove them.
"""

ACTIVE_MIMES = frozenset({'text/html', 'image/svg+xml', 'application/xhtml+xml'})


@dataclass(frozen=True)
class Magic:
    """
    A signature at the start of a file.

    Attributes:
        prefix: Leading bytes.
        mime: Type it proves.
        kind: Viewer kind.
        offset: Where the prefix starts.
        weak: Short enough to appear in text; ignored when the head is text.
    """

    prefix: bytes
    mime:   str
    kind:   str
    offset: int = 0
    weak:   bool = False


MAGIC: Tuple[Magic, ...] = (
    Magic(b'\x89PNG\r\n\x1a\n', 'image/png', 'image'),
    Magic(b'\xff\xd8\xff', 'image/jpeg', 'image'),
    Magic(b'GIF87a', 'image/gif', 'image'),
    Magic(b'GIF89a', 'image/gif', 'image'),
    Magic(b'%PDF-', 'application/pdf', 'pdf'),
    Magic(b'PK\x03\x04', 'application/zip', 'archive'),
    Magic(b'PK\x05\x06', 'application/zip', 'archive'),
    Magic(b'\x1f\x8b', 'application/gzip', 'archive'),
    Magic(b'7z\xbc\xaf\x27\x1c', 'application/x-7z-compressed', 'archive'),
    Magic(b'Rar!\x1a\x07', 'application/vnd.rar', 'archive'),
    Magic(b'\xfd7zXZ\x00', 'application/x-xz', 'archive'),
    Magic(b'BZh', 'application/x-bzip2', 'archive', weak=True),
    Magic(b'ustar', 'application/x-tar', 'archive', offset=257),
    Magic(b'\x7fELF', 'application/x-executable', 'executable'),
    Magic(b'MZ', 'application/vnd.microsoft.portable-executable', 'executable', weak=True),
    Magic(b'\xfe\xed\xfa\xce', 'application/x-mach-binary', 'executable'),
    Magic(b'\xfe\xed\xfa\xcf', 'application/x-mach-binary', 'executable'),
    Magic(b'\xce\xfa\xed\xfe', 'application/x-mach-binary', 'executable'),
    Magic(b'\xcf\xfa\xed\xfe', 'application/x-mach-binary', 'executable'),
    Magic(b'\xca\xfe\xba\xbe', 'application/x-mach-binary', 'executable'),
    Magic(b'\x00asm', 'application/wasm', 'executable'),
    Magic(b'SQLite format 3\x00', 'application/vnd.sqlite3', 'binary'),
    Magic(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1', 'application/x-ole-storage', 'binary'),
)

TEXT_TYPES: Dict[str, str] = {
    'md': 'text/markdown', 'markdown': 'text/markdown',
    'txt': 'text/plain', 'log': 'text/plain', 'text': 'text/plain',
    'json': 'application/json', 'har': 'application/json', 'jsonl': 'application/jsonl',
    'yaml': 'application/yaml', 'yml': 'application/yaml', 'toml': 'application/toml',
    'xml': 'application/xml', 'csv': 'text/csv', 'tsv': 'text/tab-separated-values',
    'html': 'text/html', 'htm': 'text/html', 'xhtml': 'application/xhtml+xml', 'svg': 'image/svg+xml',
    'css': 'text/css', 'js': 'text/javascript', 'mjs': 'text/javascript', 'ts': 'text/x-typescript',
    'py': 'text/x-python', 'rb': 'text/x-ruby', 'go': 'text/x-go', 'rs': 'text/x-rust', 'java': 'text/x-java',
    'c': 'text/x-c', 'h': 'text/x-c', 'cpp': 'text/x-c++', 'cs': 'text/x-csharp', 'php': 'text/x-php',
    'sql': 'application/sql', 'ini': 'text/plain', 'conf': 'text/plain', 'cfg': 'text/plain', 'env': 'text/plain',
    'http': 'text/plain', 'req': 'text/plain', 'diff': 'text/x-diff', 'patch': 'text/x-diff',
    'sh': 'text/x-shellscript', 'bash': 'text/x-shellscript', 'zsh': 'text/x-shellscript',
    'ps1': 'text/plain', 'bat': 'text/plain', 'cmd': 'text/plain', 'vbs': 'text/plain',
}
"""
Extensions of text formats and the type each is served as.
"""

BINARY_TYPES: Dict[str, Tuple[str, ...]] = {
    'png': ('image/png',), 'jpg': ('image/jpeg',), 'jpeg': ('image/jpeg',), 'gif': ('image/gif',),
    'webp': ('image/webp',), 'pdf': ('application/pdf',),
    'zip': ('application/zip',), 'docx': ('application/zip',), 'xlsx': ('application/zip',),
    'pptx': ('application/zip',), 'jar': ('application/zip',), 'apk': ('application/zip',),
    'gz': ('application/gzip',), 'tgz': ('application/gzip',), '7z': ('application/x-7z-compressed',),
    'rar': ('application/vnd.rar',), 'xz': ('application/x-xz',), 'bz2': ('application/x-bzip2',),
    'tar': ('application/x-tar',),
    'exe': ('application/vnd.microsoft.portable-executable',), 'dll': ('application/vnd.microsoft.portable-executable',),
    'sqlite': ('application/vnd.sqlite3',), 'db': ('application/vnd.sqlite3',),
}
"""
Extensions of binary formats and the signatures that may back them.
"""

EXECUTABLE_EXTENSIONS = frozenset({
    'exe', 'dll', 'sys', 'scr', 'com', 'msi', 'msp', 'cpl', 'so', 'dylib', 'elf',
    'apk', 'ipa', 'jar', 'appimage', 'deb', 'rpm', 'pkg', 'dmg', 'wasm',
})

SCRIPT_EXTENSIONS = frozenset({'sh', 'bash', 'zsh', 'ps1', 'psm1', 'bat', 'cmd', 'vbs', 'vbe', 'wsf', 'hta', 'lnk', 'scpt'})


@dataclass(frozen=True)
class Sniffed:
    """
    What a file is.

    Attributes:
        mime: Type it is served and listed as.
        kind: `markdown`, `text`, `image`, `pdf`, `archive`,
            `executable` or `binary`.
        flags: Sorted flag names.
        quarantined: Kept but never previewed, read by agents or
            downloaded without acknowledgement.
        proven: The type comes from the bytes, not only the name.
    """

    mime:        str
    kind:        str
    flags:       Tuple[str, ...] = ()
    quarantined: bool = False
    proven:      bool = False

    @property
    def text(self) -> bool:
        """
        Whether the content is UTF-8 text.
        """

        return self.kind in TEXT_KINDS


def is_text(head: bytes) -> bool:
    """
    Whether the leading bytes are UTF-8 text (an empty file is text).

    A multi-byte character cut by the end of the head still counts.
    """

    if b'\x00' in head:
        return False

    try:
        codecs.getincrementaldecoder('utf-8')().decode(head, final=False)

    except UnicodeDecodeError:
        return False

    return True


def signature(head: bytes, text: bool) -> Optional[Magic]:
    """
    The signature the leading bytes carry, if any.
    """

    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
        return Magic(b'RIFF', 'image/webp', 'image')

    for magic in MAGIC:
        if magic.weak and text:
            continue

        if head[magic.offset:magic.offset + len(magic.prefix)] == magic.prefix:
            return magic

    return None


def looks_active(head: bytes) -> bool:
    """
    Whether text starts like markup a browser would run.
    """

    start = head[:1024].lstrip().lower()

    return start.startswith((b'<!doctype html', b'<html', b'<svg', b'<?xml-stylesheet')) or b'<script' in head[:4096].lower()


def classify(name: str, head: bytes) -> Sniffed:
    """
    Combine a file's name and leading bytes.

    Args:
        name: File name (only the extension is used).
        head: Up to `SNIFF_BYTES` leading bytes.

    Returns:
        Type, kind, flags and quarantine decision.
    """

    suffix = extension(name)
    text = is_text(head)
    magic = signature(head, text)
    flags = set()

    if magic is not None:
        mime, kind, proven = magic.mime, magic.kind, True
        claimed = BINARY_TYPES.get(suffix)

        if suffix in TEXT_TYPES or (claimed is not None and mime not in claimed):
            flags.add('mime_mismatch')

    elif text:
        mime, proven = TEXT_TYPES.get(suffix, 'text/plain'), False
        kind = 'markdown' if mime == 'text/markdown' else 'text'

        if suffix in BINARY_TYPES:
            flags.add('mime_mismatch')

        if mime in ACTIVE_MIMES or looks_active(head):
            flags.add('active_content')

    else:
        mime, kind, proven = 'application/octet-stream', 'binary', False

        if suffix in TEXT_TYPES or suffix in BINARY_TYPES:
            flags.add('mime_mismatch')

    if kind == 'executable' or suffix in EXECUTABLE_EXTENSIONS:
        flags.add('executable')

    if suffix in SCRIPT_EXTENSIONS or (text and head.startswith(b'#!')):
        flags.add('script')

    quarantined = 'executable' in flags

    return Sniffed(mime=mime, kind='executable' if quarantined else kind, flags=tuple(sorted(flags)), quarantined=quarantined, proven=proven)

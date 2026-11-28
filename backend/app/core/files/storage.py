"""
Managed local storage of file contents (`docs/files/storage.md`).

Contents are content-addressed per vault (`layout`): identical contents
within a vault are stored once, nothing is shared between vaults, and a
vault's contents are one directory.

Writes stream into `tmp/` while hashing and counting, stop at the limit,
are flushed to disk and then renamed into place (atomic on one
filesystem). Directories are private (0700) and files 0600 on POSIX.
"""

import asyncio
import hashlib
import os
import secrets
import shutil

from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator, BinaryIO, Iterable

from app.core.exceptions import NotFoundError
from app.core.files.layout import StorageLayout, reference
from app.core.files.limits import SNIFF_BYTES
from app.core.secure_files import PRIVATE_FILE_MODE, ensure_private_dir


CREATE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)


class LimitExceeded(Exception):
    """
    Raised while receiving content that grows past its limit; nothing is
    kept.
    """

    def __init__(self, limit: int):
        super().__init__(f'Content exceeds {limit} bytes')

        self.limit = limit


@dataclass(frozen=True)
class Received:
    """
    Content received into the temporary area, not yet placed.

    Attributes:
        path: Temporary file.
        sha256: Hex checksum.
        size: Bytes.
        head: Leading bytes, for type detection.
    """

    path:   Path
    sha256: str
    size:   int
    head:   bytes


class LocalStorage(StorageLayout):
    """
    Content-addressed contents under one private root directory.
    """

    async def receive(self, chunks: AsyncIterator[bytes], limit: int) -> Received:
        """
        Stream content into the temporary area.

        Args:
            chunks: Content, in pieces.
            limit: Most bytes accepted.

        Returns:
            The received content.

        Raises:
            LimitExceeded: More than `limit` bytes arrived; the partial
                file is removed.
        """

        ensure_private_dir(self.tmp)

        path = self.tmp / secrets.token_hex(16)
        digest = hashlib.sha256()
        head = bytearray()
        size = 0
        descriptor = os.open(path, CREATE_FLAGS, PRIVATE_FILE_MODE)

        try:
            with os.fdopen(descriptor, 'wb') as handle:
                async for chunk in chunks:
                    if not chunk:
                        continue

                    size += len(chunk)

                    if size > limit:
                        raise LimitExceeded(limit)

                    digest.update(chunk)

                    if len(head) < SNIFF_BYTES:
                        head.extend(chunk[:SNIFF_BYTES - len(head)])

                    await asyncio.to_thread(handle.write, chunk)

                await asyncio.to_thread(flush, handle)

        except BaseException:
            remove_quietly(path)
            raise

        return Received(path=path, sha256=digest.hexdigest(), size=size, head=bytes(head))

    async def receive_bytes(self, data: bytes, limit: int) -> Received:
        """
        Receive content already in memory.
        """

        async def single() -> AsyncIterator[bytes]:
            """
            The content as one piece.
            """

            yield data

        return await self.receive(single(), limit)

    async def received_bytes(self, received: Received) -> bytes:
        """
        The whole of received content, for small text that becomes a note.
        """

        return await asyncio.to_thread(received.path.read_bytes)

    def place(self, vault_id: int, received: Received) -> str:
        """
        Move received content into the vault's objects; when the vault
        already holds that checksum, the received copy is dropped.

        Returns:
            The storage reference.
        """

        target = self.object_path(vault_id, received.sha256)

        ensure_private_dir(target.parent)

        if target.is_file() and not target.is_symlink() and target.stat().st_size == received.size:
            remove_quietly(received.path)

        else:
            os.replace(received.path, target)

        return reference(vault_id, received.sha256)

    def discard(self, received: Received) -> None:
        """
        Drop received content that will not be placed.
        """

        remove_quietly(received.path)

    def remove(self, refs: Iterable[str], vault_id: int) -> int:
        """
        Delete contents no row references any more.

        Returns:
            How many were removed.
        """

        removed = 0

        for ref in refs:
            try:
                path = self.resolve(ref, vault_id)

            except NotFoundError:
                continue

            if path.is_file():
                remove_quietly(path)
                removed += 1

        return removed

    def remove_vault(self, vault_id: int) -> bool:
        """
        Delete a vault's directory with everything in it.

        Returns:
            Whether it existed.
        """

        target = self.vault_dir(vault_id)

        if not target.is_dir() or target.is_symlink():
            return False

        shutil.rmtree(target, ignore_errors=True)

        return True


def flush(handle: BinaryIO) -> None:
    """
    Flush a file to disk.
    """

    handle.flush()
    os.fsync(handle.fileno())


def remove_quietly(path: Path) -> None:
    """
    Delete a file if it is there.
    """

    try:
        os.unlink(path)

    except OSError:
        pass

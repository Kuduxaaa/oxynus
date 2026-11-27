"""
Private files: owner-only permissions and atomic writes.

Used for secrets kept on disk (the interception CA private key, the
configuration encryption key). On POSIX a private file is written with mode
0600 from the moment it exists, through a temporary file in the same
directory that is then renamed over the target, so a reader never sees a
partial or world-readable key. Its directory is tightened to 0700.

On Windows, POSIX modes do not apply: `os.chmod` only toggles the read-only
flag. Files inherit the ACL of their directory, which under the user
profile (the default locations) grants access to the user, SYSTEM and
Administrators only. Keep secret directories inside the profile there.
"""

import logging
import os
import stat
import tempfile

from pathlib import Path
from typing import Union


logger = logging.getLogger('phantom.secure_files')

POSIX = os.name == 'posix'

PRIVATE_FILE_MODE = 0o600
PRIVATE_DIR_MODE  = 0o700

PathLike = Union[str, os.PathLike]


def ensure_private_dir(path: PathLike) -> None:
    """
    Create a directory if needed and restrict it to its owner (POSIX).

    Args:
        path: Directory path.
    """

    os.makedirs(path, mode=PRIVATE_DIR_MODE, exist_ok=True)

    if POSIX:
        tighten(path, PRIVATE_DIR_MODE)


def tighten(path: PathLike, mode: int) -> None:
    """
    Remove group and other permissions beyond a mode (POSIX only).

    Args:
        path: File or directory owned by this process's user.
        mode: Widest allowed permission bits.
    """

    if not POSIX:
        return

    current = stat.S_IMODE(os.stat(path).st_mode)

    if current & ~mode:
        try:
            os.chmod(path, current & mode)
            logger.info('Restricted permissions of %s to %o', path, current & mode)

        except OSError:
            logger.warning('Cannot restrict permissions of %s (mode %o)', path, current, exc_info=True)


def write_private_file(path: PathLike, data: bytes) -> None:
    """
    Atomically write a file readable only by its owner.

    Args:
        path: Destination file.
        data: Content.

    Raises:
        OSError: If the file cannot be written.
    """

    target = Path(path)
    ensure_private_dir(target.parent)

    descriptor, temporary = tempfile.mkstemp(prefix=f'.{target.name}.', suffix='.tmp', dir=target.parent)

    try:
        if POSIX:
            os.fchmod(descriptor, PRIVATE_FILE_MODE)

        with os.fdopen(descriptor, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

        os.replace(temporary, target)

    except BaseException:
        try:
            os.unlink(temporary)

        except OSError:
            pass

        raise


def is_private(path: PathLike) -> bool:
    """
    Whether a file grants nothing to group or others (always True off POSIX).

    Args:
        path: File path.

    Returns:
        True when the mode has no group or other bits set.
    """

    if not POSIX:
        return True

    return stat.S_IMODE(os.stat(path).st_mode) & 0o077 == 0

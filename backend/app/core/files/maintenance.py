"""
Storage cleanup run before the workstation serves requests: incomplete
uploads, directories of deleted vaults and contents no revision
references (orphans).
"""

import re

from dataclasses import dataclass
from typing import Set

from app.core.files.layout import reference
from app.core.files.storage import LocalStorage, remove_quietly, shred


VAULT_DIRECTORY = re.compile(r'^v(?P<vault>[1-9][0-9]{0,11})$')


@dataclass
class SweepReport:
    """
    What one sweep removed.

    Attributes:
        tmp: Incomplete uploads.
        vaults: Directories of vaults that no longer exist.
        objects: Contents no revision references.
    """

    tmp:     int = 0
    vaults:  int = 0
    objects: int = 0


def sweep(storage: LocalStorage, vault_ids: Set[int], referenced: Set[str]) -> SweepReport:
    """
    Remove everything no row needs.

    Only safe while no upload is in flight, which is why it runs on start.

    Args:
        storage: The storage.
        vault_ids: Vaults that exist.
        referenced: Every storage reference the revision rows hold.

    Returns:
        The counts removed.
    """

    report = SweepReport()

    if storage.tmp.is_dir():
        for entry in storage.tmp.iterdir():
            remove_quietly(entry)
            report.tmp += 1

    if not storage.root.is_dir():
        return report

    for entry in storage.root.iterdir():
        match = VAULT_DIRECTORY.match(entry.name)

        if match is None or not entry.is_dir() or entry.is_symlink():
            continue

        vault_id = int(match['vault'])

        if vault_id not in vault_ids:
            report.vaults += int(storage.remove_vault(vault_id))
            continue

        for path in (entry / 'objects').glob('*/*'):
            if reference(vault_id, path.name) not in referenced:
                (shred if storage.secure(vault_id) else remove_quietly)(path)
                report.objects += 1

    return report

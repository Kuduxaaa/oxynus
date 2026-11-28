"""
Capability manifest entries of vault files (`docs/files/index.md`).

The backend and MCP surface is Phase E; the File Explorer at `/files`
is Phase F. Folder rename and delete go through the note folder routes,
which Notes declares.
"""

from typing import Tuple

from app.mcp.capabilities import Capability


def gui(*functions: str) -> Tuple[str, ...]:
    """
    Interface calls of `filesApi`.
    """

    return tuple(f'filesApi.{function}' for function in functions)

FILES = (
    Capability(
        name   = 'Vault files (upload, create, list, search, metadata, rename, move, tags, duplicate, archive)',
        rest   = (
            'GET /vaults/{vault_id}/files',
            'POST /vaults/{vault_id}/files',
            'POST /vaults/{vault_id}/files/upload',
            'GET /vaults/{vault_id}/files/{file_id}',
            'PATCH /vaults/{vault_id}/files/{file_id}',
            'POST /vaults/{vault_id}/files/{file_id}/duplicate',
            'POST /vaults/{vault_id}/files/{file_id}/archive',
            'POST /vaults/{vault_id}/files/{file_id}/unarchive',
        ),
        mcp    = ('file_list', 'file_get', 'file_create', 'file_update'),
        tests  = ('test_files_api.py', 'test_files_safety.py', 'test_files_isolation.py', 'test_mcp_files.py'),
        policy = 'Vault-isolated; safe names; type read from the bytes; executables quarantined; size limits and quota enforced on backend',
        notes  = (
            ('mcp', 'files grant (plus notes grant for note-backed Markdown); names redacted; text files only; binary upload, archive are user actions'),
            ('gui', 'Files page (G E): places, folder tree shared with Notes, list or grid, search, sort, multi-select, drag to move, drop to upload, rename in place, pin, duplicate, archive; every row has a right-click menu'),
        ),
        gui    = gui('list', 'get', 'create', 'upload', 'update', 'duplicate', 'archive', 'unarchive'),
    ),
    Capability(
        name   = 'File contents (text, preview, download, save, replace, integrity)',
        rest   = (
            'GET /vaults/{vault_id}/files/{file_id}/text',
            'PUT /vaults/{vault_id}/files/{file_id}/text',
            'GET /vaults/{vault_id}/files/{file_id}/preview',
            'GET /vaults/{vault_id}/files/{file_id}/content',
            'PUT /vaults/{vault_id}/files/{file_id}/content',
            'GET /vaults/{vault_id}/files/{file_id}/verify',
        ),
        mcp    = ('file_read', 'file_write'),
        tests  = ('test_files_content.py', 'test_files_safety.py', 'test_mcp_files.py'),
        policy = 'Untrusted content: never executed or rendered; nosniff and sandbox CSP on downloads; quarantined files need acknowledge_risk; optimistic concurrency with expected_version',
        notes  = (
            ('mcp', 'text only, bounded, redacted by policy, placeholders refused; binary and quarantined content never sent'),
            ('gui', 'text edited in place (Ctrl+S, version check, conflict offers their version); images and PDF from the sandboxed content route; a bounded hex view for the rest; Verify in the inspector; replacing content by upload is not offered yet'),
        ),
        gui    = (*gui('text', 'saveText', 'preview', 'verify'), 'link:kinds:/vaults/{}/files/{}/content'),
    ),
    Capability(
        name   = 'File revisions',
        rest   = (
            'GET /vaults/{vault_id}/files/{file_id}/revisions',
            'GET /vaults/{vault_id}/files/{file_id}/revisions/{number}',
            'GET /vaults/{vault_id}/files/{file_id}/revisions/{number}/content',
            'POST /vaults/{vault_id}/files/{file_id}/revisions/{number}/restore',
        ),
        mcp    = ('file_revisions',),
        tests  = ('test_files_revisions.py', 'test_files_notes.py', 'test_mcp_files.py'),
        policy = 'Content-addressed (restore copies nothing); bounded retention per file; note-backed files use the note history',
        notes  = (
            ('mcp', 'history only; restoring is a user action'),
            ('gui', 'inspector lists revisions and restores one after a confirmation in place; the bytes of an older revision are not offered yet'),
        ),
        gui    = gui('revisions', 'restoreRevision'),
    ),
    Capability(
        name   = 'File trash (delete, restore, purge)',
        rest   = (
            'DELETE /vaults/{vault_id}/files/{file_id}',
            'POST /vaults/{vault_id}/files/{file_id}/restore',
            'POST /vaults/{vault_id}/files/{file_id}/purge',
            'DELETE /vaults/{vault_id}/files/trash',
        ),
        mcp    = ('file_delete',),
        tests  = ('test_files_lifecycle.py', 'test_mcp_files.py'),
        policy = 'Delete moves to the trash; purge only from the trash and only by the user; unreferenced contents removed after commit',
        notes  = (
            ('mcp', 'file_delete moves to the trash (files.delete); restore, purge and emptying the trash are user actions'),
            ('gui', 'Trash place: restore, delete for good (confirmed in the row) and Empty trash (confirmed)'),
        ),
        gui    = gui('trash', 'restore', 'purge', 'emptyTrash'),
    ),
    Capability(
        name   = 'File storage and folders (statistics, starter folders, shared folder tree)',
        rest   = (
            'GET /vaults/{vault_id}/files/stats',
            'POST /vaults/{vault_id}/files/starter-folders',
        ),
        mcp    = ('file_stats', 'file_folder_list', 'file_folder_create'),
        tests  = ('test_files_lifecycle.py', 'test_mcp_files.py'),
        policy = 'Quota and limits configured per installation; folders are the note folder tree',
        notes  = (
            ('mcp', 'statistics and folders with files grants; folder rename and delete use the note folder routes'),
            ('gui', 'sidebar footer counts files and bytes; an empty folder tree offers the starter folders'),
        ),
        gui    = gui('stats', 'starterFolders'),
    ),
)

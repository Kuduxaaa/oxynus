# File storage

Status: **design** (Phase E).

Metadata lives in the database; contents live behind a storage adapter.
The first adapter is managed local storage. S3-compatible and private
remote storage can be added behind the same interface; none is required.

## Layout

```
~/.phantom/files/                  (PHANTOM_DATA_DIR/files)
  tmp/                             uploads in progress
  v<vault_id>/objects/ab/<sha256>  immutable contents, one per checksum per vault
```

- Content-addressed **per vault**: identical contents inside a vault are
  stored once; nothing is ever shared between vaults, so deleting or
  exporting a vault touches one directory.
- Directories are created 0700 and files 0600 with the existing helpers
  (`core/secure_files.py`).
- A storage reference looks like `local:v3/ab/<sha256>`. It is produced and
  resolved only by the adapter, never built from a user-supplied name, so
  file names cannot steer where bytes are read or written. Resolved paths
  must stay under the storage root after following links (`realpath`),
  and symbolic links are not followed when opening.

## Writing

1. Stream the upload in chunks into `tmp/`, hashing as it arrives and
   stopping at the per-file limit or the vault quota.
2. `fsync`, then move it into `objects/` with an atomic rename on the same
   filesystem (skipped when that checksum already exists in the vault).
3. Insert the metadata and revision rows in one database transaction.
4. If the transaction fails, remove the object unless another revision
   references it.

On start a sweeper removes stale `tmp/` entries and objects no revision
references, and reports what it removed.

## Names

Names are normalised (Unicode NFC), trimmed and checked: no path
separators, no `.` or `..`, no control characters, no reserved device
names (`CON`, `NUL`, …), at most 255 bytes. Names are unique per folder,
case-insensitively.

## Limits

Configurable per installation: maximum file size (default 100 MiB), vault
quota (default 5 GiB), revisions kept per file (count and bytes). Uploads
over the limit are refused before they are stored.

## Reading

Downloads stream from the adapter with `Content-Disposition: attachment`,
`X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox;
default-src 'none'` and `Cache-Control: no-store`. Text previews and agent
reads are bounded and pass through the redaction policy that applies to
the reader.

## Backup and restore

The database plus the `files/` directory are the complete state; a vault's
files are the `v<vault_id>` directory plus its rows. The portable export
writes the folder structure, the files and a `manifest.json` with
metadata, checksums and revisions.

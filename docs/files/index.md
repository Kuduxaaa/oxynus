# Vault files

Status: **design** (Phases E, F and G).

Every vault has its own file workspace. Files are research objects: they
have identity, a folder, provenance, revisions, tags, links to other
research objects and an owner (the vault). Nothing outside the vault can
reach them.

## What a file is

| Field | Notes |
|---|---|
| `id` | stable; references use it, so renames and moves never break links |
| `vault_id` | owner; deleting the vault deletes its files |
| `folder_id` | the vault's folder tree (shared with Notes) or none |
| `name`, `ext`, `mime` | name unique per folder, case-insensitive; safe names only |
| `size`, `sha256` | of the current revision |
| `storage_ref` | opaque, resolved only by the storage adapter |
| `current_revision_id`, `version` | `version` increases on every change (optimistic concurrency) |
| `note_id` | set when the file is a Markdown document backed by a note |
| `source` | provenance: upload, created, agent, saved from a request, imported |
| `actor`, `actor_agent_id` | who changed it last, from the authenticated principal |
| `archived_at` | archived files stay readable and restorable |
| `created_at`, `updated_at` | |

## Folders

Files and notes share **one folder tree per vault** (`note_folders`), so a
folder means the same thing in Notes and in Files. No structure is
imposed; "Create starter folders" offers Research, Evidence, Payloads,
Notes, Reports, Scripts, Documents and Attachments.

## Operations

Upload (several files, drag and drop), new file, new folder, rename, move,
duplicate, download, archive, restore, delete, search, sort, tags,
bookmarks, multi-selection and bulk actions. Every operation is a backend
operation with the same rules for the interface, REST and MCP.

## Revisions

Every change to a file's content creates a revision: number, checksum,
size, actor, time and an optional message. Revisions can be compared (the
Comparer's text and byte views), restored (as a new revision) and
downloaded. Retention keeps a bounded number and size of revisions per
file (configurable); **revisions referenced as evidence or by a final
report snapshot are pinned** and never pruned.

## Links to research objects

`[[file:id]]` works everywhere references work (notes, reports, agent
messages) with backlinks and graph nodes. Explicit attachments link a file
(and optionally a specific revision) to a finding, report, conversation,
target, flow or scan **by reference**; contents are never copied. A file
used as evidence keeps the revision and checksum it was attached with. A
file with pinned revisions can be archived but not deleted, so a finalised
report snapshot never loses its evidence.

## Safety

- Uploaded files are never executed, unpacked or fetched from.
- Previews of untrusted documents run without Phantom's privileges: HTML
  and SVG are shown as source or in a sandboxed frame without scripts,
  downloads are served with `nosniff` and a sandboxing content security
  policy.
- Agents read only text files, within size limits, through the redaction
  policy; binary content is never forwarded to model providers.
- File content is data. It can never grant or widen an agent's access.

## Storage statistics and export

Per vault: total size, file count, revision storage, largest files,
archived files and the configured quota. Orphan detection and cleanup run
on start. A portable export packs the folder structure, files and a
metadata manifest under the export redaction policy.

See [File storage](storage.md) for storage internals, [Markdown files and notes](markdown-notes.md)
for how Markdown files and notes are one document, and
`design/vault-files.md` for the interface.

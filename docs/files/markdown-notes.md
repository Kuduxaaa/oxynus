# Markdown files and notes

Status: **design** (Phase G).

A Markdown document in Phantom is **one** object with two views: the
Research Notebook and the file workspace. There is never a second copy.

## The rule

- The note's body (`research_notes.body`) is the only content source of a
  Markdown document.
- A Markdown file is a `vault_files` row with `note_id` set. It has no
  stored bytes of its own: downloading it serves the note body.
- Note revisions are that file's revisions.
- Opening the file in Files opens the same note in the live Markdown editor
  (Live, Source and Read, `[[` links, backlinks, tags, revision history,
  graph).

Every note gets a file row; every Markdown file created in Files creates a
note. Saving in Notes updates the file row (size, checksum, version, time)
in the same transaction, and both `note.updated` and `file.updated` are
announced, so both views change at once.

## Why notes keep the content

Note bodies already drive search, link extraction on save, revisions,
backlinks, the graph, export and agent tools. Moving the body into file
storage would rebuild all of that and risk existing notes. Keeping the body
in the note and pointing the file at it keeps every note id, link, revision
and tag exactly as it is.

## Names, titles and folders

A file has a **name** (`Login bypass.md`); a note has a **title**. They
start equal and are then independent: renaming the file does not retitle
the note and the other way round. Moving the file moves the note (one
folder tree). References use ids, so renames and moves never break them.

## Concurrent edits

Notes and files gain a `version` that increases with every change. Saves
from the editor, Files and agents send the version they started from; if
someone else saved in between, the save is refused with `409 conflict`
carrying the current text and version. The editor then offers to keep
yours, take theirs or compare both in the Comparer. Agents that omit the
version keep today's behaviour (last write wins) and are attributed.

## Uploading Markdown

A `.md` upload up to the note size limit (1 MiB) becomes a note-backed
file. A larger one is stored as a plain text file, and the interface says
why it cannot open in Notes.

## Migration

1. Create the file tables.
2. For every existing note, insert a file row pointing at it: same folder,
   name from the title (`<title>.md`, made unique in the folder), size and
   checksum of the body, the note's actor, times and archive state.
3. Add `version` to notes.

Note ids, bodies, links, revisions, tags and folders are not touched.

## References and the graph

`[[file:id]]` and `[[note:id]]` for the same document resolve to the same
node in the graph (the note), and the backlinks of either include links
made with the other.

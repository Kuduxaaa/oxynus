# Incident runbook

What to do when something goes wrong, and how to check in advance that
recovery works.

## Stop testing at once

**Emergency stop** (**Stop all active work** in the command palette,
Ctrl K, or `POST /api/v1/system/halt`) cancels running and queued scans, pauses
Intruder attacks and refuses every new active request until you resume.
Capture of your own browser traffic goes on. Agents cannot stop or
resume.

## Revoke access

| Situation | Do |
|---|---|
| An agent token may be exposed | Settings › AI & Agents › Access: revoke the token; its running attacks pause and its scans are cancelled |
| A model provider key may be exposed | rotate it at the provider, then replace it in Settings › AI & Agents |
| The server's access token may be exposed | edit `PHANTOM_ACCESS_TOKEN` in `/opt/phantom/.env`, then `phantom update` (every session signs in again) |
| A webhook secret may be exposed | Settings › Integrations: New secret |
| A plugin misbehaves | Settings › Plugins: Disable, then Uninstall |
| The configuration key may be exposed | rotate every stored secret above; the key protects them |

Then check the [audit trail](./audit.md): what the token or agent did,
and **Verify now** to confirm the trail itself was not changed.

## Back up and verify

- Server: `phantom backup` writes an archive; `phantom verify <archive>`
  checks that the dump is complete, the files are readable and the
  encryption key is inside, and prints its SHA-256. CI runs the same
  backup, verify and restore on every change.
- Workstation: `python -m scripts.backup create` and
  `python -m scripts.backup verify <archive>` ([Backup](./backup.md)).

Copy archives off the machine; an archive holds the keys, so store it as
carefully as the `.env`.

## Recovery drill

Run this every few months, and after changing how you host Phantom:

1. Take a backup and `phantom verify` it.
2. On a spare server (or a local VM), run the installer.
3. Copy the archive over and `phantom restore` it.
4. Sign in with the token from the archive's `.env`.
5. Check: vault count and names, the newest finding, a note, a report
   export, that a stored provider key still works (it needs the restored
   configuration key), and **Verify now** on the audit trail.
6. Write down how long it took and anything that was missing, then
   remove the spare server.

A drill that cannot complete step 5 is the incident you want to find
before a real one.

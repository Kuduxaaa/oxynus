# Releases and supply chain

Phantom is delivered continuously from `main`: every commit that passes
CI is built into server images. There are no numbered releases yet; a
commit is the version.

## Images

After CI passes, the Deploy workflow builds two images and pushes them to
GitHub Container Registry:

```text
ghcr.io/kuduxaaa/phantom-backend:<commit>   and :latest
ghcr.io/kuduxaaa/phantom-frontend:<commit>  and :latest
```

Each carries the commit it was built from
(`org.opencontainers.image.revision`), an SBOM and build provenance
attestation, and a keyless **cosign signature** made by the Deploy
workflow itself.

### Verifying a signature

```bash
cosign verify ghcr.io/kuduxaaa/phantom-backend:latest \
  --certificate-identity-regexp '^https://github.com/Kuduxaaa/oxynus/\.github/workflows/deploy\.yml@' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

A valid signature proves the image was built by this repository's Deploy
workflow from the commit in its label, not uploaded by anyone else.
Inspect the SBOM with:

```bash
docker buildx imagetools inspect <image> --format '{{ json .SBOM }}'
```

## Dependencies

- Backend: `requirements.txt` states the supported ranges;
  `requirements.lock` pins every package, transitive ones included, as
  resolved for the image (Python 3.12 on Linux). The image and CI's
  Python 3.12 tests install from the lock; the Python 3.14 tests install
  the ranges, so a new release of a dependency shows up in CI before it
  reaches the lock.
- Interface and documentation: `package-lock.json` pins every package;
  CI installs with `npm ci`.
- Dependency audits, an SBOM and a secret scan run in the Security
  workflow on every push.

## Security updates

1. Report a vulnerability privately (`SECURITY.md`).
2. The fix lands on `main` with a test that shows the problem is gone;
   an advisory is published once it is fixed.
3. CI passes, the Deploy workflow publishes signed images.
4. A server takes it with `phantom update` (a backup is taken first); a
   workstation pulls `main` and restarts.

Only the latest commit receives fixes.

## Supported platforms

| | Tested in CI | Expected to work |
|---|---|---|
| Server installer | Ubuntu (GitHub's `ubuntu-latest`) with Docker Compose v2, PostgreSQL 16 | Debian, Fedora and other Linux with Docker Engine and Compose v2 |
| Backend | Python 3.12 and 3.14 on Linux with SQLite; migrations both ways on PostgreSQL 16 | Windows and macOS for a workstation |
| Interface | Node 22 build and component tests | current Chrome, Edge, Firefox, Safari |

Upgrades apply database migrations when the backend starts; they only
add tables and columns or widen them, so `phantom rollback` to the previous commit keeps
working. Known gaps are listed in the
[status page](../roadmap/status.md).

## Desktop packaging

A desktop installer is not built yet: the service contracts (API, MCP,
plugin SDK) are still settling, and a workstation runs from Docker
Compose or the repository today.

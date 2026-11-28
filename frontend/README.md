# Phantom interface

The web interface of Phantom: a Vue 3 and TypeScript single-page
application built with Vite. It talks to the backend only through the REST
API under `/api` and the realtime WebSocket; the backend is the source of
truth and the browser keeps interface preferences only.

The usual way to run it is `python run.py` from the repository root, which
starts the backend and this interface together. The commands below are for
working on the interface alone. They need Node.js 20.19+ or 22.12+.

## Install

```bash
npm install
```

## Develop

```bash
npm run dev
```

The dev server listens on port 5173 and forwards `/api` (including the
WebSocket) to the backend at `http://127.0.0.1:8000`. Set
`PHANTOM_API_URL` to use another backend address.

## Test

```bash
npm test
```

Runs the Vitest unit tests (`src/**/__tests__`).

```bash
npm run type-check
```

Type-checks the application with `vue-tsc`.

## Build

```bash
npm run build
```

Type-checks and writes the production bundle to `dist/`. The Docker image
serves that bundle with nginx.

## Layout

| Folder | Holds |
|---|---|
| `src/api/` | Typed REST client, realtime channel, adapters |
| `src/stores/` | Pinia stores, filled from the backend and kept current by events |
| `src/components/` | Atoms, molecules, organisms, module folders and `ui` primitives |
| `src/composables/` | Panels, table preferences, keyboard handling, flow actions |
| `src/utils/` | Pure helpers (HTTP syntax, diffing, secret masking) with unit tests |
| `src/views/` | One page per area |
| `scripts/build-icons.mjs` | Renders the raster icons in `public/` (`npm run icons`) |

How the interface fits into the rest of Phantom is described in
[Architecture](../docs/architecture.md).

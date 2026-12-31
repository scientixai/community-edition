# Scientix.ai Community Edition

A laptop-runnable reference deployment built on Antares Core, an NGSI-LD context broker. Stand it up locally to practice the linked-data ideas from the CDISC US Interchange talk.

## Quick start

```bash
docker compose -f docker-compose.yaml up -d --build
curl -sS http://127.0.0.1:1026/health
```

The first build compiles Antares Core from source for your platform. Open http://localhost:8080 for the walkthrough.

If port `1026` is already taken on your machine, use the local overlay (broker on `19091`, web on `18080`):

```bash
docker compose -f docker-compose.yaml -f docker-compose.local-run.yaml up -d --build
curl -sS http://127.0.0.1:19091/health
```

Manage the stack with `./scripts/ce.sh up|down|demo|status|logs`. See `docs/getting-started.md` for the installer.

## Upgrading from an earlier release

This release uses Antares Core with embedded SQLite storage. It uses a new
Compose project name, `antares-community-edition`, and a new broker data
volume, `antares-core-data`. New lake provenance sidecars are written under
`.provenance/`.

Stop the earlier stack before starting this release. Start with fresh data
and reload your sources rather than upgrading an older broker volume in
place. The lake uses the bind mount `./lake/data`; back up and move any
existing lake files before starting fresh.

## What to try next

- See `docs/getting-started.md` and `docs/architecture.md`.
- HTTP API contracts (OpenAPI 3.1, version 1): `docs/api/openapi.yaml` and `docs/contracts.md`.
- Prefer full IRIs over bare local type strings when querying (linked data travels with the identifier).

## Contributing and security

- How to report issues, share feedback, and run the proof scripts: `CONTRIBUTING.md`.
- How to report a vulnerability privately: `SECURITY.md`.
- License, attribution, and marks: `LICENSE`, `NOTICE`, `ATTRIBUTION.md`, `TRADEMARKS.md`.

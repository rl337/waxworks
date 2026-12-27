# Local environment layout

## Motivation

Credentials and machine-local state scatter easily. A single `.env/` root keeps
git and Docker images clean.

## Requirements

### ENV-01: Secrets root

All credentials, authorizations, identifiers, and other non-shareable materials
MUST live under `.env/` (see `.cursor/rules/env-secrets.mdc`).

### ENV-02: Optional local data

When a project needs durable machine-local data such as SQLite databases, it SHOULD use
`.env/data/` (or another path under `.env/`) and bind-mount that path into
containers rather than writing into the tracked tree.

Production outputs and caches MUST follow PROD-08 and PROD-11–12 under outer
`build/`. Required production inputs belong in maintained sources.

### ENV-03: Tracked examples

Committed templates (e.g. `config.example.json`, `.env.example`) MUST use
placeholders only and MUST NOT include live secrets.

### ENV-04: Docker

Dockerfiles MUST NOT `COPY` or `ADD` `.env/`. Runtime injection or mounts only.

## Acceptance anchors

1. `.gitignore` / `.dockerignore` exclude `.env/` contents except the tracked README.
2. Fresh clones run without a developer’s private `.env/` (tests use memory/temp fixtures).

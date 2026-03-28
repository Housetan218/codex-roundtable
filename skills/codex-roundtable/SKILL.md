---
name: codex-roundtable
description: Use when a user wants local multi-participant discussion orchestration and the request should be routed to codex-roundtable CLI commands.
---

# codex-roundtable

## Purpose

This skill is a thin trigger and routing layer. It maps user intent to the local
`codex-roundtable` CLI and keeps orchestration logic inside the Python package.

## Route Intents To CLI

- Start one round:
  `codex-roundtable discuss --topic "<topic>" --workspace "<path>" --session "<name>"`
- Check environment and bridge availability:
  `codex-roundtable doctor`
- Inspect session continuity:
  `codex-roundtable status --workspace "<path>" --session "<name>"`
- View a saved run:
  `codex-roundtable show --run-id "<run-id>" --format json`
- Reset one session state:
  `codex-roundtable forget --workspace "<path>" --session "<name>"`
- Remove old files:
  `codex-roundtable gc --max-age-days 30`

## Session Naming Guidance

Prefer explicit, stable session names such as `design`, `api-review`, or `release-qa`.
Session continuity is keyed by workspace + session name, so reusing the same name keeps
participant thread continuity.

## Boundaries

- Do not embed orchestration logic in this skill.
- Do not directly invoke bridge internals.
- Do not add custom synthesis logic in this document.
- Keep this skill focused on command routing and usage hints.

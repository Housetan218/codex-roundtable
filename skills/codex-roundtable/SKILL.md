---
name: codex-roundtable
description: Use when a user wants local multi-participant discussion orchestration and the request should be routed to codex-roundtable CLI commands.
---

# codex-roundtable

## Purpose

This skill is a thin trigger and routing layer. It maps user intent to the local
`codex-roundtable` CLI and keeps orchestration logic inside the Python package.

## Trigger Rules

Route to `codex-roundtable` for explicit multi-participant intent such as:

- `roundtable 一下这个方案`
- `让 cc 和 opencode 都看一下`
- `做一个多方 review`
- `圆桌会议讨论这个设计`
- `让他们先给意见，再 follow up 一次`

Do not route to `codex-roundtable` for single-participant intent such as:

- `问问 cc`
- `让 oc 看一下`
- `Claude 怎么看`
- `给 cc review 一下`
- `给 opencode 看看`

Single-participant requests should stay on the corresponding bridge skill or CLI.

## Route Intents To CLI

- Start one round:
  `codex-roundtable discuss --topic "<topic>" --workspace "<path>" --session "<name>"`
- Start one round and allow one bounded second round:
  `codex-roundtable discuss --topic "<topic>" --workspace "<path>" --session "<name>" --follow-up-once`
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
- Do not treat single-model requests as roundtable requests.
- Keep this skill focused on command routing and usage hints.

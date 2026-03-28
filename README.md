# codex-roundtable

`codex-roundtable` is a standalone local orchestrator that runs one moderated discussion round
across fixed participants and saves auditable artifacts.

## Purpose

- Run one discussion round per command with Codex as moderator.
- Collect participant responses from bridge CLIs (`codex2claude`, `codex2opencode`).
- Produce conservative synthesis and persist JSON + Markdown artifacts.
- Preserve session continuity with lock-based concurrency control.

## Boundaries

- This repository is an orchestrator, not a framework.
- Bridge repositories stay separate; this package shells out to bridge CLIs.
- v1 supports a single round only.
- v1 participants are fixed to `claude` and `opencode`.

## Install

```bash
python3 -m pip install -e .
```

Source-tree execution without installation is also supported:

```bash
PYTHONPATH=orchestrator python3 -m codex_roundtable --help
```

## Quick Start

```bash
# Check local dependencies and writable state home
codex-roundtable doctor

# Run one discussion round (session continuity is keyed by workspace + session)
codex-roundtable discuss \
  --topic "Should we split this repo into bridge and orchestrator?" \
  --workspace "$PWD" \
  --session architecture \
  --timeout 60

# Inspect persisted state and artifacts
codex-roundtable status --workspace "$PWD" --session architecture
codex-roundtable show --run-id run-20260328T120000000000Z --format json
codex-roundtable show --run-id run-20260328T120000000000Z --format markdown
```

## Commands

| Command | Purpose |
| --- | --- |
| `codex-roundtable discuss --topic ... --workspace ... --session ...` | Runs one discussion round and prints a concise summary. |
| `codex-roundtable doctor [--workspace ... --session ...]` | Emits JSON diagnostics for state home, participant bridges, and optional session state. |
| `codex-roundtable status --workspace ... --session ...` | Prints persisted session JSON. |
| `codex-roundtable show --run-id ... --format json|markdown` | Prints one persisted run artifact. |
| `codex-roundtable forget --workspace ... --session ...` | Deletes session state + lock file only (keeps run artifacts). |
| `codex-roundtable gc --max-age-days N` | Deletes old unlocked session/run files. |

## Doctor Output

`codex-roundtable doctor` returns JSON with these top-level keys:

- `ok`: overall health boolean.
- `roundtable_home`: path/read-write checks.
- `participants`: bridge command availability for `claude` and `opencode`.
- `session_state`: optional session check (`ok`, `missing`, `skipped`, or error states).

## Troubleshooting

- `participants.*.status=missing` in `doctor`:
  install or expose `codex2claude` and `codex2opencode` on `PATH`.
- `workspace does not exist`:
  pass an existing path to `--workspace`.
- `Session lock conflict`:
  another process is using the same workspace/session key; retry after it completes.
- `run artifact not found` from `show`:
  check `--run-id` and `--format`, or list files under `~/.codex/codex-roundtable/runs/`.

## State Layout

Default state root is `~/.codex/codex-roundtable`. Override with `CODEX_ROUNDTABLE_HOME`.

- `sessions/<session_key>/session.json`
- `sessions/<session_key>/session.lock`
- `runs/<session_key>/<run_id>.json`
- `runs/<session_key>/<run_id>.md`
- `logs/sessions/<session_key>.jsonl`
- `logs/runs/<session_key>/<run_id>.jsonl`

## Compatibility Matrix

| Component | v1 Support |
| --- | --- |
| Python | 3.11+ |
| OS | macOS and Linux |
| Discussion rounds | Single round only |
| Moderator | Codex (fixed) |
| Participants | `claude`, `opencode` |
| Participant transport | External bridge CLIs (`codex2claude`, `codex2opencode`) |

# AGENTS.md - codex-roundtable

This repository ships a standalone orchestration CLI. Keep behavior explicit, auditable, and small.

## Repo Summary

- Product: local multi-participant discussion orchestrator.
- Runtime: Python package under `orchestrator/codex_roundtable/`.
- Entry command: `codex-roundtable`.
- State: persisted under `~/.codex/codex-roundtable` (or `CODEX_ROUNDTABLE_HOME`).

## Core Invariants

- One initial round always runs; one optional second round may run when `--follow-up-once` is set.
- Fixed moderator: Codex.
- Supported participants in v2.1: `claude`, `opencode`.
- Participant integration stays at bridge CLI boundary (`codex2claude`, `codex2opencode`).
- Synthesis must remain conservative and attributable (no opaque semantic fusion).
- Session continuity is keyed by `(workspace, session)` and protected by per-session file locks.
- `forget` removes session state only; run artifacts remain available.

## Important Commands

```bash
# Local source-tree execution
PYTHONPATH=orchestrator python3 -m codex_roundtable --help

# Editable install
python3 -m pip install -e .

# Primary CLI flows
codex-roundtable doctor
codex-roundtable discuss --topic "..." --workspace "$PWD" --session design --timeout 60
codex-roundtable discuss --topic "..." --workspace "$PWD" --session design --timeout 60 --follow-up-once
codex-roundtable status --workspace "$PWD" --session design
codex-roundtable show --run-id run-... --format json
codex-roundtable forget --workspace "$PWD" --session design
codex-roundtable gc --max-age-days 30
```

## Test Workflow (unittest)

```bash
# Full suite
PYTHONPATH=orchestrator python3 -m unittest discover -s tests -p 'test_*.py' -v

# Task 10 targeted docs/smoke checks
PYTHONPATH=orchestrator python3 -m unittest tests.test_skill_docs tests.test_real_roundtable_smoke -v

# Packaging validation
python3 -m pip install build twine
python3 -m build
python3 -m twine check dist/*
```

`tests/test_real_roundtable_smoke.py` is opt-in and skips unless
`CODEX_ROUNDTABLE_RUN_REAL_SMOKE=1`.

## File Map

- `orchestrator/codex_roundtable/cli.py`: parser and command handlers.
- `orchestrator/codex_roundtable/orchestrator.py`: one-round plus optional second-round flow.
- `orchestrator/codex_roundtable/participants.py`: bridge command builders + subprocess adapter.
- `orchestrator/codex_roundtable/moderator.py`: fixed prompts + conservative synthesis rules.
- `orchestrator/codex_roundtable/diagnostics.py`: `doctor` payload assembly.
- `orchestrator/codex_roundtable/session_store.py`: atomic JSON read/write helpers.
- `orchestrator/codex_roundtable/locking.py`: lock acquisition and stale-lock conflict behavior.
- `orchestrator/codex_roundtable/paths.py`: state/artifact/log path layout.
- `tests/`: unittest coverage.
- `skills/codex-roundtable/SKILL.md`: thin CLI-routing skill definition.

## Coding Guidance

- Python 3.11+ with type hints on function signatures.
- Keep modules focused and stdlib-first.
- Prefer explicit data shapes over framework-like abstractions.
- Keep line length to 100 chars where practical and follow Black-style formatting.
- Do not pull bridge-repo internals into this repository.

## Change Discipline

- Update docs and tests when command behavior or invariants change.
- Keep CI/release workflows minimal and maintainable.
- If behavior is uncertain, verify via targeted unittest before claiming completion.

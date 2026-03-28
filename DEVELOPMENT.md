# Development

## Local Environment

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -U pip
python3 -m pip install -e .
```

Run without install:

```bash
PYTHONPATH=orchestrator python3 -m codex_roundtable --help
```

## Targeted Test Commands

```bash
# Full test suite
PYTHONPATH=orchestrator python3 -m unittest discover -s tests -p 'test_*.py' -v

# Docs and skill consistency checks
PYTHONPATH=orchestrator python3 -m unittest tests.test_skill_docs -v

# Opt-in real smoke checks (skipped by default)
PYTHONPATH=orchestrator python3 -m unittest tests.test_real_roundtable_smoke -v
```

Enable real smoke checks:

```bash
CODEX_ROUNDTABLE_RUN_REAL_SMOKE=1 \
PYTHONPATH=orchestrator \
python3 -m unittest tests.test_real_roundtable_smoke -v
```

## Local Smoke Commands

```bash
codex-roundtable doctor
codex-roundtable discuss --topic "Reply with one recommendation." --workspace "$PWD" --session smoke
codex-roundtable status --workspace "$PWD" --session smoke
```

Artifact inspection:

```bash
codex-roundtable show --run-id <run-id> --format json
codex-roundtable show --run-id <run-id> --format markdown
```

Session cleanup:

```bash
codex-roundtable forget --workspace "$PWD" --session smoke
codex-roundtable gc --max-age-days 30
```

## Debug Paths

- CLI dispatch: `orchestrator/codex_roundtable/cli.py`
- One-round orchestration: `orchestrator/codex_roundtable/orchestrator.py`
- Bridge command construction and subprocess normalization:
  `orchestrator/codex_roundtable/participants.py`
- Prompt and synthesis behavior: `orchestrator/codex_roundtable/moderator.py`
- State layout and persistence:
  `orchestrator/codex_roundtable/paths.py` and `orchestrator/codex_roundtable/session_store.py`
- Locking: `orchestrator/codex_roundtable/locking.py`
- Diagnostics: `orchestrator/codex_roundtable/diagnostics.py`

## Packaging Checks

```bash
python3 -m pip install build twine
python3 -m build
python3 -m twine check dist/*
```

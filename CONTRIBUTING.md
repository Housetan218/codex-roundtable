# Contributing

## Prerequisites

- Python 3.11+
- `pip`
- Optional for real integration smoke: `codex2claude` and `codex2opencode` on `PATH`

## Local Setup

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -U pip
python3 -m pip install -e .
```

Source-tree invocation without install:

```bash
PYTHONPATH=orchestrator python3 -m codex_roundtable --help
```

## Test Commands

```bash
# Full unit test suite
PYTHONPATH=orchestrator python3 -m unittest discover -s tests -p 'test_*.py' -v

# Targeted docs + opt-in smoke tests from Task 10
PYTHONPATH=orchestrator python3 -m unittest tests.test_skill_docs tests.test_real_roundtable_smoke -v
```

Opt-in real smoke execution:

```bash
CODEX_ROUNDTABLE_RUN_REAL_SMOKE=1 \
PYTHONPATH=orchestrator \
python3 -m unittest tests.test_real_roundtable_smoke -v
```

## Packaging Validation

```bash
python3 -m pip install build twine
python3 -m build
python3 -m twine check dist/*
```

## Release Checklist

1. Ensure all unittest suites pass locally.
2. Ensure packaging validation passes (`build` + `twine check`).
3. Confirm docs match current v2.1 CLI behavior and command set, including `--follow-up-once`.
4. Bump `project.version` and `codex_roundtable.version.__version__` together.
5. Commit and push.
6. Create a version tag (`vX.Y.Z`) to trigger the release workflow.

## Documentation Expectations

- Keep docs aligned with real v2.1 behavior:
  one initial round, one optional second round, fixed participants, conservative synthesis, and
  lock-based sessions.
- Keep the skill doc thin:
  it should route user intent to `codex-roundtable` commands, not duplicate runtime logic.
- Do not document bridge internals as part of this repository; bridge repos are separate.

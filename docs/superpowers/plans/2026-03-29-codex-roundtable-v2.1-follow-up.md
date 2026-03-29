# codex-roundtable v2.1 Follow-Up Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one optional second round to `codex-roundtable discuss` via `--follow-up-once`, while keeping the skill thin and the orchestrator bounded.

**Architecture:** Extend the existing single-run orchestration to support at most two rounds when explicitly enabled. Keep participant set fixed, reuse existing thread bindings, use one conservative follow-up prompt template, and preserve auditable JSON/Markdown artifacts.

**Tech Stack:** Python 3.11+, stdlib, existing `unittest` suite, existing CLI/orchestrator modules

---

## File Map

- Modify: `orchestrator/codex_roundtable/cli.py`
  Add `--follow-up-once` parsing and CLI wiring.
- Modify: `orchestrator/codex_roundtable/orchestrator.py`
  Add two-round orchestration, stop reasons, and v2.1 artifact fields.
- Modify: `orchestrator/codex_roundtable/moderator.py`
  Add fixed follow-up prompt builder and bounded follow-up reason helpers.
- Modify: `orchestrator/codex_roundtable/rendering.py`
  Render round grouping, round count, and stop reason.
- Modify: `README.md`
  Document `--follow-up-once`.
- Modify: `ARCHITECTURE.md`
  Document two-round bounded flow.
- Modify: `DEVELOPMENT.md`
  Add v2.1 smoke and targeted test commands.
- Modify: `skills/codex-roundtable/SKILL.md`
  Document follow-up intent and non-triggering single-participant rule.
- Create/Modify tests:
  - `tests/test_moderator.py`
  - `tests/test_discuss_flow_mock.py`
  - `tests/test_failures.py`
  - `tests/test_rendering.py`
  - `tests/test_cli_smoke.py`
  - `tests/test_skill_docs.py`

## Task 1: Extend Moderator For Fixed Follow-Up Prompts

**Files:**
- Modify: `orchestrator/codex_roundtable/moderator.py`
- Test: `tests/test_moderator.py`

- [ ] **Step 1: Write failing tests for follow-up reason and fixed follow-up prompt generation**

Add tests for:

- follow-up not needed when successful first-round responses materially converge
- follow-up reason becomes `clarify_difference` when successful responses differ
- follow-up prompt includes original topic and first-round participant-attributed digests
- unknown or empty successful payloads do not produce follow-up prompts

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_moderator -v
```

Expected:

- FAIL because follow-up helpers do not exist yet.

- [ ] **Step 3: Implement minimal follow-up helpers**

Add explicit helpers such as:

- `derive_follow_up_reason(successful_payloads) -> str | None`
- `build_follow_up_prompt(topic, successful_payloads) -> str`

Constraints:

- use one fixed prompt template
- no classifier framework
- no extra synthesis fields

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_moderator -v
```

Expected:

- PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/moderator.py tests/test_moderator.py
git commit -m "feat: add bounded follow-up prompt helpers"
```

## Task 2: Extend Orchestrator For Optional Round Two

**Files:**
- Modify: `orchestrator/codex_roundtable/orchestrator.py`
- Test: `tests/test_discuss_flow_mock.py`
- Test: `tests/test_failures.py`

- [ ] **Step 1: Write failing orchestration tests**

Add tests for:

- `run_discussion(..., follow_up_once=False)` preserves v1 one-round behavior
- `run_discussion(..., follow_up_once=True)` runs round two when follow-up is needed
- same thread binding is passed to both rounds for each participant
- `follow_up_not_needed` stops after round one even when enabled
- round-two all-failed still returns degraded success if round one had usable input
- artifact includes:
  - `version = "2.1"`
  - `follow_up_enabled`
  - `follow_up_reason`
  - `stop_reason`
  - second round only when actually executed

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_discuss_flow_mock tests.test_failures -v
```

Expected:

- FAIL because orchestration does not yet support round two.

- [ ] **Step 3: Implement minimal orchestration changes**

Implementation requirements:

- add `follow_up_once: bool = False` to `run_discussion(...)`
- run round one exactly as before
- if enabled and needed:
  - build one follow-up prompt
  - ask only participants that succeeded in round one
  - reuse the same thread names
  - collect round two as `round_index = 2`, `prompt_role = "follow_up"`
- update artifact fields
- keep stop reasons finite:
  - `round_one_complete`
  - `follow_up_not_needed`
  - `follow_up_complete`
  - `follow_up_failed`
  - `all_participants_failed`

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_discuss_flow_mock tests.test_failures -v
```

Expected:

- PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/orchestrator.py tests/test_discuss_flow_mock.py tests/test_failures.py
git commit -m "feat: add optional second discussion round"
```

## Task 3: Update Rendering And CLI Surface

**Files:**
- Modify: `orchestrator/codex_roundtable/rendering.py`
- Modify: `orchestrator/codex_roundtable/cli.py`
- Test: `tests/test_rendering.py`
- Test: `tests/test_cli_smoke.py`

- [ ] **Step 1: Write failing tests**

Add tests for:

- markdown renders round-one and round-two sections separately
- markdown includes stop reason when present
- stdout summary includes round count and stop reason
- CLI accepts `--follow-up-once` and passes it into `run_discussion`

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_rendering tests.test_cli_smoke -v
```

Expected:

- FAIL because rendering/CLI do not yet expose the new flow.

- [ ] **Step 3: Implement minimal rendering and CLI updates**

Requirements:

- `discuss` gets `--follow-up-once`
- markdown remains concise but round-aware
- stdout summary remains one line
- no new top-level commands

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_rendering tests.test_cli_smoke -v
```

Expected:

- PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/rendering.py orchestrator/codex_roundtable/cli.py tests/test_rendering.py tests/test_cli_smoke.py
git commit -m "feat: expose follow-up option in cli and rendering"
```

## Task 4: Update Docs And Skill Guidance

**Files:**
- Modify: `README.md`
- Modify: `ARCHITECTURE.md`
- Modify: `DEVELOPMENT.md`
- Modify: `skills/codex-roundtable/SKILL.md`
- Test: `tests/test_skill_docs.py`

- [ ] **Step 1: Write failing docs tests**

Extend tests to assert:

- README mentions `--follow-up-once`
- skill doc states single-participant requests must not trigger roundtable
- skill doc includes multi-participant trigger examples and follow-up examples

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_skill_docs -v
```

Expected:

- FAIL because docs do not yet mention v2.1 flow.

- [ ] **Step 3: Update docs**

Requirements:

- keep skill thin
- explicitly document:
  - `--follow-up-once`
  - bounded second round only
  - single-participant non-trigger rule
  - example natural-language triggers for roundtable

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest tests.test_skill_docs -v
```

Expected:

- PASS

- [ ] **Step 5: Commit**

```bash
git add README.md ARCHITECTURE.md DEVELOPMENT.md skills/codex-roundtable/SKILL.md tests/test_skill_docs.py
git commit -m "docs: document v2.1 bounded follow-up flow"
```

## Task 5: Full Verification And Real Smoke Gate

**Files:**
- No planned source changes unless verification exposes issues

- [ ] **Step 1: Run full unit suite**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Expected:

- all tests PASS

- [ ] **Step 2: Run packaging validation**

Run:

```bash
python3 -m venv .venv-release
. .venv-release/bin/activate
python3 -m pip install build twine
.venv-release/bin/python -m build
.venv-release/bin/python -m twine check dist/*
```

Expected:

- build succeeds
- `twine check` passes

- [ ] **Step 3: Run doctor smoke**

Run:

```bash
PYTHONPATH=orchestrator python3 -m codex_roundtable doctor
```

Expected:

- command succeeds structurally
- exit code depends on local bridge availability

- [ ] **Step 4: Optional real follow-up smoke**

Run only if both bridges are installed and authenticated:

```bash
codex-roundtable discuss \
  --topic "Reply with one concise recommendation. If needed, use one follow-up round." \
  --workspace "$PWD" \
  --session smoke \
  --follow-up-once \
  --timeout 60
```

Expected:

- run completes
- artifact contains one or two rounds

- [ ] **Step 5: Commit any verification fixes**

If verification exposed issues:

```bash
git add <relevant files>
git commit -m "fix: address v2.1 verification issues"
```

## Notes For Execution

- Keep v2.1 strictly bounded to one optional second round
- Do not add new top-level commands
- Do not add retry/resume logic
- Do not introduce participant extensibility machinery
- Preserve backward compatibility when rendering older artifacts
- Keep single-participant requests out of roundtable skill routing

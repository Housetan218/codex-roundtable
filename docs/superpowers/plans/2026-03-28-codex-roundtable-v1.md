# codex-roundtable v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a stable local CLI orchestrator that runs a single-round multi-participant discussion with Codex as moderator and Claude/Opencode as participants, with auditable artifacts and diagnostics.

**Architecture:** The product is a standalone Python CLI package. The core owns orchestration, session state, locking, rendering, and diagnostics. Participant-specific communication stays outside the core behind small adapters that invoke bridge CLIs or equivalent local participant CLIs.

**Tech Stack:** Python 3.11+, stdlib-first package structure, `unittest`, `setuptools`, GitHub Actions, PyPI packaging.

---

## Target File Structure

Create this repository layout and keep each file narrowly scoped:

- `pyproject.toml`
  Python package metadata and console entrypoint.
- `README.md`
  User-facing install, usage, and troubleshooting.
- `CONTRIBUTING.md`
  Developer setup, tests, release checklist.
- `AGENTS.md`
  Agent and contributor boundaries, invariants, commands.
- `ARCHITECTURE.md`
  Layering, flow, state model, locking, artifacts.
- `DEVELOPMENT.md`
  Daily workflow, smoke tests, debug paths.
- `skills/codex-roundtable/SKILL.md`
  Thin skill wrapper for the CLI.
- `orchestrator/codex_roundtable/__init__.py`
  Package export surface.
- `orchestrator/codex_roundtable/__main__.py`
  `python -m codex_roundtable` entrypoint.
- `orchestrator/codex_roundtable/version.py`
  Package version constant.
- `orchestrator/codex_roundtable/errors.py`
  Error classes and exit code mapping.
- `orchestrator/codex_roundtable/models.py`
  Dataclasses for sessions, bindings, run artifacts, diagnostics.
- `orchestrator/codex_roundtable/paths.py`
  State-root and artifact path resolution.
- `orchestrator/codex_roundtable/logging_utils.py`
  UTC time helpers and append-only JSONL logging.
- `orchestrator/codex_roundtable/session_store.py`
  Atomic JSON reads/writes for session state and run artifacts.
- `orchestrator/codex_roundtable/locking.py`
  Per-session file locking with stale-lock handling.
- `orchestrator/codex_roundtable/participants.py`
  Participant adapters and participant metadata.
- `orchestrator/codex_roundtable/moderator.py`
  Hardcoded participant prompt builders and synthesis prompt logic.
- `orchestrator/codex_roundtable/rendering.py`
  JSON-to-Markdown rendering and concise stdout summary formatting.
- `orchestrator/codex_roundtable/diagnostics.py`
  `doctor` checks and diagnostics payload assembly.
- `orchestrator/codex_roundtable/orchestrator.py`
  Main single-round orchestration flow.
- `orchestrator/codex_roundtable/cli.py`
  CLI parser and command handlers.
- `tests/test_package_metadata.py`
  Packaging metadata checks.
- `tests/test_paths.py`
  Path layout and environment override behavior.
- `tests/test_session_store.py`
  Session state persistence and corruption handling.
- `tests/test_locking.py`
  Same-session exclusion and stale-lock behavior.
- `tests/test_participant_adapters.py`
  Adapter subprocess success, timeout, malformed output, missing binary.
- `tests/test_moderator.py`
  Prompt construction and synthesis behavior.
- `tests/test_discuss_flow_mock.py`
  End-to-end orchestration with mocked participants.
- `tests/test_failures.py`
  Partial failure and full failure behavior.
- `tests/test_rendering.py`
  Markdown rendering and stdout summary shape.
- `tests/test_admin_commands.py`
  `status`, `show`, `doctor`, `forget`, `gc`.
- `tests/test_cli_smoke.py`
  CLI parser and minimal smoke coverage.
- `tests/test_skill_docs.py`
  Skill/README consistency checks.
- `tests/test_real_roundtable_smoke.py`
  Opt-in real integration smoke.
- `.github/workflows/test.yml`
  CI for unit tests and packaging validation.
- `.github/workflows/release.yml`
  Tag-driven build and PyPI publish.

## Task 1: Bootstrap Package And Repository Skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `orchestrator/codex_roundtable/__init__.py`
- Create: `orchestrator/codex_roundtable/__main__.py`
- Create: `orchestrator/codex_roundtable/version.py`
- Test: `tests/test_package_metadata.py`

- [ ] **Step 1: Write the failing metadata test**

```python
import pathlib
import tomllib
import unittest


class PackageMetadataTest(unittest.TestCase):
    def test_project_metadata_and_entrypoint_exist(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[1]
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "codex-roundtable")
        self.assertEqual(data["project"]["requires-python"], ">=3.11")
        self.assertEqual(
            data["project"]["scripts"]["codex-roundtable"],
            "codex_roundtable.cli:main",
        )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest tests.test_package_metadata -v`
Expected: FAIL because `pyproject.toml` and package files do not exist yet.

- [ ] **Step 3: Write the minimal package skeleton**

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "codex-roundtable"
version = "0.1.0"
description = "Local multi-participant discussion orchestrator for Codex"
readme = "README.md"
requires-python = ">=3.11"
dependencies = []

[project.scripts]
codex-roundtable = "codex_roundtable.cli:main"

[tool.setuptools]
package-dir = {"" = "orchestrator"}

[tool.setuptools.packages.find]
where = ["orchestrator"]
```

```python
# orchestrator/codex_roundtable/version.py
__version__ = "0.1.0"
```

```python
# orchestrator/codex_roundtable/__main__.py
from .cli import main


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest tests.test_package_metadata -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml orchestrator/codex_roundtable/__init__.py orchestrator/codex_roundtable/__main__.py orchestrator/codex_roundtable/version.py tests/test_package_metadata.py
git commit -m "chore: bootstrap codex-roundtable package"
```

## Task 2: Add Core Models, Paths, Logging, And Error Mapping

**Files:**
- Create: `orchestrator/codex_roundtable/errors.py`
- Create: `orchestrator/codex_roundtable/models.py`
- Create: `orchestrator/codex_roundtable/paths.py`
- Create: `orchestrator/codex_roundtable/logging_utils.py`
- Test: `tests/test_paths.py`

- [ ] **Step 1: Write failing tests for state-root resolution and environment overrides**

```python
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class PathsTest(unittest.TestCase):
    def test_roundtable_home_defaults_under_home_codex(self) -> None:
        from codex_roundtable.paths import roundtable_home

        with tempfile.TemporaryDirectory() as temp_dir:
            with mock.patch.dict(os.environ, {"HOME": temp_dir}, clear=False):
                self.assertEqual(
                    roundtable_home(),
                    Path(temp_dir) / ".codex" / "codex-roundtable",
                )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_paths -v`
Expected: FAIL because `paths.py` does not exist.

- [ ] **Step 3: Implement shared models, path helpers, log appender, and exit codes**

```python
# orchestrator/codex_roundtable/errors.py
EXIT_OK = 0
EXIT_RUNTIME_ERROR = 1
EXIT_TIMEOUT = 2
EXIT_LOCK_CONFLICT = 3
EXIT_INVALID_ARGUMENTS = 4
EXIT_STATE_CORRUPTION = 5
EXIT_ALL_PARTICIPANTS_FAILED = 6
```

```python
# orchestrator/codex_roundtable/models.py
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class ParticipantBinding:
    participant_id: str
    thread_name: str | None
    last_used_at: str | None
    run_count: int = 0
```

```python
# orchestrator/codex_roundtable/paths.py
import os
from pathlib import Path


def roundtable_home() -> Path:
    override = os.environ.get("CODEX_ROUNDTABLE_HOME")
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / ".codex" / "codex-roundtable"
```

- [ ] **Step 4: Run the targeted tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_paths -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/errors.py orchestrator/codex_roundtable/models.py orchestrator/codex_roundtable/paths.py orchestrator/codex_roundtable/logging_utils.py tests/test_paths.py
git commit -m "feat: add core roundtable models and path helpers"
```

## Task 3: Implement Session Store And Atomic Persistence

**Files:**
- Create: `orchestrator/codex_roundtable/session_store.py`
- Test: `tests/test_session_store.py`

- [ ] **Step 1: Write failing tests for session save/load, artifact write, and corruption handling**

```python
import tempfile
import unittest
from pathlib import Path


class SessionStoreTest(unittest.TestCase):
    def test_session_state_roundtrip(self) -> None:
        from codex_roundtable.models import RoundtableSession
        from codex_roundtable.session_store import load_session, save_session

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "session.json"
            state = RoundtableSession(
                session_key="abc",
                workspace_root="/tmp/project",
                session_name="design",
                created_at="2026-03-28T00:00:00Z",
                last_used_at="2026-03-28T00:00:00Z",
                participant_bindings=[],
            )
            save_session(path, state)
            loaded = load_session(path)
            self.assertEqual(loaded.session_key, "abc")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_session_store -v`
Expected: FAIL because session dataclasses and store functions are incomplete.

- [ ] **Step 3: Add roundtable session/run dataclasses and atomic store functions**

```python
# orchestrator/codex_roundtable/models.py
@dataclass(slots=True)
class RoundtableSession:
    session_key: str
    workspace_root: str
    session_name: str
    created_at: str
    last_used_at: str
    participant_bindings: list[ParticipantBinding] = field(default_factory=list)
```

```python
# orchestrator/codex_roundtable/session_store.py
import json
from pathlib import Path


def _atomic_write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    temp_path.replace(path)
```

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_session_store -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/models.py orchestrator/codex_roundtable/session_store.py tests/test_session_store.py
git commit -m "feat: add atomic session and artifact persistence"
```

## Task 4: Add Session Locking With Conflict And Stale-Lock Handling

**Files:**
- Create: `orchestrator/codex_roundtable/locking.py`
- Test: `tests/test_locking.py`

- [ ] **Step 1: Write failing tests for same-session exclusion and stale lock detection**

```python
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path


class LockingTest(unittest.TestCase):
    def test_same_session_conflict_returns_lock_error(self) -> None:
        from codex_roundtable.locking import acquire_session_lock, LockConflictError

        with tempfile.TemporaryDirectory() as temp_dir:
            lock_path = Path(temp_dir) / "session.lock"
            with acquire_session_lock(lock_path):
                with self.assertRaises(LockConflictError):
                    with acquire_session_lock(lock_path):
                        pass
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_locking -v`
Expected: FAIL because locking module does not exist.

- [ ] **Step 3: Implement POSIX file locking with mtime-based stale-lock check**

```python
import fcntl
import time
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def acquire_session_lock(path: Path, stale_after_seconds: int = 600):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        handle.seek(0)
        handle.truncate()
        handle.write(str(int(time.time())))
        handle.flush()
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
```

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_locking -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/locking.py tests/test_locking.py
git commit -m "feat: add per-session locking"
```

## Task 5: Implement Participant Metadata And Thin Adapters

**Files:**
- Create: `orchestrator/codex_roundtable/participants.py`
- Test: `tests/test_participant_adapters.py`

- [ ] **Step 1: Write failing tests for adapter success, timeout, missing binary, and malformed output**

```python
import tempfile
import textwrap
import unittest
from pathlib import Path


class ParticipantAdaptersTest(unittest.TestCase):
    def test_adapter_returns_structured_success(self) -> None:
        from codex_roundtable.participants import invoke_participant

        result = invoke_participant(
            participant_id="claude",
            prompt="Review this",
            workspace_root="/tmp/project",
            thread_name="design",
            timeout_seconds=30,
        )
        self.assertEqual(result["participant_id"], "claude")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_participant_adapters -v`
Expected: FAIL because adapter module does not exist.

- [ ] **Step 3: Implement explicit participant specs and adapter invocation**

```python
PARTICIPANTS = {
    "claude": {
        "command_builder": build_claude_command,
        "supports_threads": True,
    },
    "opencode": {
        "command_builder": build_opencode_command,
        "supports_threads": True,
    },
}
```

```python
def invoke_participant(
    participant_id: str,
    prompt: str,
    workspace_root: str,
    thread_name: str | None,
    timeout_seconds: int,
) -> dict[str, object]:
    ...
```

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_participant_adapters -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/participants.py tests/test_participant_adapters.py
git commit -m "feat: add participant adapters"
```

## Task 6: Implement Moderator Prompting And Synthesis

**Files:**
- Create: `orchestrator/codex_roundtable/moderator.py`
- Test: `tests/test_moderator.py`

- [ ] **Step 1: Write failing tests for participant-specific prompt construction and synthesis formatting**

```python
import unittest


class ModeratorTest(unittest.TestCase):
    def test_build_participant_prompt_is_participant_specific(self) -> None:
        from codex_roundtable.moderator import build_participant_prompt

        claude_prompt = build_participant_prompt("claude", "Review this API split")
        opencode_prompt = build_participant_prompt("opencode", "Review this API split")
        self.assertNotEqual(claude_prompt, opencode_prompt)
        self.assertIn("maintainability", claude_prompt.lower())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_moderator -v`
Expected: FAIL because moderator module does not exist.

- [ ] **Step 3: Implement hardcoded prompt builders and synthesis helpers**

```python
def build_participant_prompt(participant_id: str, topic: str) -> str:
    if participant_id == "claude":
        return (
            "Review the following topic with emphasis on correctness, "
            f"maintainability, and long-term design quality.\n\nTopic:\n{topic}"
        )
    if participant_id == "opencode":
        return (
            "Review the following topic with emphasis on implementation "
            f"feasibility, execution risk, and engineering tradeoffs.\n\nTopic:\n{topic}"
        )
    raise ValueError(participant_id)
```

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_moderator -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/moderator.py tests/test_moderator.py
git commit -m "feat: add moderator prompt and synthesis helpers"
```

## Task 7: Implement Rendering And Human Output Formatting

**Files:**
- Create: `orchestrator/codex_roundtable/rendering.py`
- Test: `tests/test_rendering.py`

- [ ] **Step 1: Write failing tests for Markdown rendering and concise summary output**

```python
import unittest


class RenderingTest(unittest.TestCase):
    def test_render_markdown_contains_consensus_and_disagreements(self) -> None:
        from codex_roundtable.rendering import render_markdown

        markdown = render_markdown(
            {
                "topic": "Split repos?",
                "synthesis": {
                    "consensus": ["Keep bridge repos separate"],
                    "disagreements": ["How much adapter abstraction to add"],
                    "risks": ["Premature framework creep"],
                    "recommendation": "Keep adapters minimal",
                    "confidence": "medium",
                },
                "rounds": [],
            }
        )
        self.assertIn("Consensus", markdown)
        self.assertIn("Disagreements", markdown)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_rendering -v`
Expected: FAIL because rendering module does not exist.

- [ ] **Step 3: Implement Markdown renderer and concise stdout formatter**

```python
def render_markdown(artifact: dict[str, object]) -> str:
    synthesis = artifact["synthesis"]
    return (
        f"# Discussion: {artifact['topic']}\n\n"
        f"## Consensus\n- " + "\n- ".join(synthesis["consensus"]) + "\n\n"
        f"## Disagreements\n- " + "\n- ".join(synthesis["disagreements"])
    )
```

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_rendering -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/rendering.py tests/test_rendering.py
git commit -m "feat: add artifact rendering"
```

## Task 8: Implement Single-Round Orchestration Core

**Files:**
- Create: `orchestrator/codex_roundtable/orchestrator.py`
- Test: `tests/test_discuss_flow_mock.py`
- Test: `tests/test_failures.py`

- [ ] **Step 1: Write failing orchestration tests for success, degraded success, and all-failed runs**

```python
import unittest
from unittest import mock


class DiscussFlowMockTest(unittest.TestCase):
    def test_discuss_success_writes_synthesis_when_one_or_more_participants_succeed(self) -> None:
        from codex_roundtable.orchestrator import run_discussion

        with mock.patch("codex_roundtable.participants.invoke_participant") as invoke:
            invoke.side_effect = [
                {"participant_id": "claude", "status": "success", "response": "A", "duration_ms": 10, "error_detail": None},
                {"participant_id": "opencode", "status": "success", "response": "B", "duration_ms": 12, "error_detail": None},
            ]
            artifact = run_discussion(topic="Split repos?", workspace=".", session_name="design")
            self.assertEqual(artifact["status"], "ok")
            self.assertIn("synthesis", artifact)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_discuss_flow_mock tests.test_failures -v`
Expected: FAIL because orchestration flow does not exist.

- [ ] **Step 3: Implement orchestration flow with one round, parallel dispatch, and degraded handling**

```python
def run_discussion(
    topic: str,
    workspace: str,
    session_name: str,
    participants: list[str] | None = None,
    timeout_seconds: int = 60,
) -> dict[str, object]:
    ...
```

Implementation requirements:

- canonicalize workspace root
- derive deterministic session key
- load/create roundtable session
- acquire session lock
- build participant prompts
- dispatch participant calls in parallel
- collect results into one `rounds[0]["responses"]`
- if at least one participant succeeds, build synthesis
- if all participants fail, raise mapped error after writing failed artifact
- write JSON artifact and Markdown rendering
- update participant bindings and session metadata
- append structured log event

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_discuss_flow_mock tests.test_failures -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/orchestrator.py tests/test_discuss_flow_mock.py tests/test_failures.py
git commit -m "feat: implement single-round discussion orchestration"
```

## Task 9: Implement CLI Commands And Diagnostics

**Files:**
- Create: `orchestrator/codex_roundtable/diagnostics.py`
- Create: `orchestrator/codex_roundtable/cli.py`
- Test: `tests/test_admin_commands.py`
- Test: `tests/test_cli_smoke.py`

- [ ] **Step 1: Write failing tests for `discuss`, `status`, `show`, `doctor`, `forget`, and `gc`**

```python
import json
import unittest
from unittest import mock


class AdminCommandsTest(unittest.TestCase):
    def test_doctor_reports_ok_when_participants_are_available(self) -> None:
        from codex_roundtable.cli import main

        stdout_parts: list[str] = []
        with mock.patch("codex_roundtable.diagnostics.collect_doctor_payload") as collect, mock.patch(
            "sys.stdout.write", side_effect=stdout_parts.append
        ):
            collect.return_value = {"ok": True, "participants": {"claude": {"status": "ok"}}}
            exit_code = main(["doctor"])
        self.assertEqual(exit_code, 0)
        self.assertTrue(json.loads("".join(stdout_parts))["ok"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_admin_commands tests.test_cli_smoke -v`
Expected: FAIL because CLI and diagnostics modules do not exist.

- [ ] **Step 3: Implement CLI parser and admin command behavior**

Required command behavior:

- `discuss --topic ... --workspace ... --session ... --timeout ...`
- `status --workspace ... --session ...`
- `show --run-id ... --format json|markdown`
- `doctor --workspace ... --session ...`
- `forget --workspace ... --session ...`
- `gc --max-age-days 30`

Implementation notes:

- keep exit code mapping centralized in `errors.py`
- `doctor` outputs JSON
- `status` outputs session JSON
- `show` reads existing run artifacts only
- `forget` removes session state and bindings only
- `gc` preserves active/locked sessions and removes old artifacts

- [ ] **Step 4: Run tests**

Run: `PYTHONPATH=orchestrator python3 -m unittest tests.test_admin_commands tests.test_cli_smoke -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add orchestrator/codex_roundtable/diagnostics.py orchestrator/codex_roundtable/cli.py tests/test_admin_commands.py tests/test_cli_smoke.py
git commit -m "feat: add CLI commands and diagnostics"
```

## Task 10: Add Docs, Skill, And Real-World Verification Surface

**Files:**
- Create: `README.md`
- Create: `CONTRIBUTING.md`
- Create: `AGENTS.md`
- Create: `ARCHITECTURE.md`
- Create: `DEVELOPMENT.md`
- Create: `skills/codex-roundtable/SKILL.md`
- Create: `tests/test_skill_docs.py`
- Create: `tests/test_real_roundtable_smoke.py`
- Create: `.github/workflows/test.yml`
- Create: `.github/workflows/release.yml`

- [ ] **Step 1: Write failing docs/skill consistency tests**

```python
import pathlib
import unittest


class SkillDocsTest(unittest.TestCase):
    def test_readme_mentions_doctor_and_discuss(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[1]
        readme = (root / "README.md").read_text(encoding="utf-8")
        self.assertIn("codex-roundtable discuss", readme)
        self.assertIn("codex-roundtable doctor", readme)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_skill_docs -v`
Expected: FAIL because docs and skill files do not exist.

- [ ] **Step 3: Write documentation and workflows**

Documentation requirements:

- README explains product purpose, boundaries, install, commands, doctor, troubleshooting, compatibility matrix
- CONTRIBUTING explains editable install, test commands, release checklist
- AGENTS explains boundaries, invariants, commands, common files
- ARCHITECTURE explains layers, flow, state model, adapters, locking, outputs
- DEVELOPMENT explains local setup, test matrix, smoke commands, debug paths
- SKILL stays thin and routes high-signal user intents to the CLI
- CI runs unit tests and packaging validation
- release workflow builds and publishes on tags

- [ ] **Step 4: Run the full planned verification bar**

Run:

```bash
PYTHONPATH=orchestrator python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 -m venv .venv-release
. .venv-release/bin/activate
python3 -m pip install build twine
.venv-release/bin/python -m build
.venv-release/bin/python -m twine check dist/*
```

Expected:

- all unit tests PASS
- build succeeds
- `twine check` passes

- [ ] **Step 5: Run opt-in real smoke checks**

Run:

```bash
codex-roundtable doctor
codex-roundtable discuss --topic "Reply with a short architecture recommendation only." --workspace "$PWD" --session smoke --timeout 60
```

Expected:

- `doctor` returns healthy JSON when local participant CLIs are configured
- `discuss` writes JSON and Markdown artifacts and prints a concise summary

- [ ] **Step 6: Commit**

```bash
git add README.md CONTRIBUTING.md AGENTS.md ARCHITECTURE.md DEVELOPMENT.md skills/codex-roundtable/SKILL.md tests/test_skill_docs.py tests/test_real_roundtable_smoke.py .github/workflows/test.yml .github/workflows/release.yml
git commit -m "docs: add roundtable docs, skill, and release workflows"
```

## Final Verification Checklist

- [ ] `PYTHONPATH=orchestrator python3 -m unittest discover -s tests -p 'test_*.py' -v`
- [ ] `python3 -m venv .venv-release`
- [ ] `. .venv-release/bin/activate && python3 -m pip install build twine`
- [ ] `.venv-release/bin/python -m build`
- [ ] `.venv-release/bin/python -m twine check dist/*`
- [ ] `codex-roundtable doctor`
- [ ] `codex-roundtable discuss --topic "Reply with one concise recommendation only." --workspace "$PWD" --session smoke --timeout 60`

## Notes For Execution

- Keep the skill thin throughout implementation.
- Do not import bridge internals.
- Prefer explicit code over abstraction layers.
- Do not expand to multi-round orchestration during v1 execution.
- Preserve failure artifacts even when `forget` removes session state.

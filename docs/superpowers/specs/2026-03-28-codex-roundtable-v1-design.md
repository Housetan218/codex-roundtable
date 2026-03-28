# codex-roundtable v1 Design

## Overview

`codex-roundtable` is a standalone local CLI orchestrator for multi-participant technical discussion and review.

Its purpose is not to be a chat UI, a remote service, or a generic agent platform. Its purpose is to let Codex run a structured roundtable with a small fixed set of local participants and produce auditable outputs.

The initial stable product target is:

- local-only
- CLI-first
- auditability-first
- bridge-reuse-first
- stable v1 over minimal demo

Current participant target set:

- Codex as moderator
- Claude as participant
- Opencode as participant

## Product Goal

The core workflow is:

1. Codex receives a topic from the user.
2. Codex asks Claude and Opencode for independent viewpoints.
3. Codex synthesizes the responses.
4. The tool outputs:
   - consensus points
   - disagreement points
   - risks
   - recommendation
   - raw participant response records

Primary use cases:

- solution discussion
- architecture review
- code review second and third opinion
- decision comparison

## Non-Goals

The following are explicitly out of scope for v1:

- web product
- GUI
- hosted or remote service
- database-backed orchestration system
- universal multi-model platform
- generic plugin framework
- arbitrary moderator selection
- automatic multi-round debate
- failed-run resume
- reimplementation of bridge internals

## Design Principles

The design inherits the confirmed lessons from `codex2claude`:

- single-responsibility repositories are more stable
- skills must remain thin
- session/state/locking/error translation belong inside the product that owns the runtime contract
- diagnostics are a first-class feature
- documentation must exist from day 1

For `codex-roundtable`, those principles become:

- roundtable owns orchestration, not single-model transport
- bridges own participant-specific communication details
- the CLI is the product surface
- artifacts must be easy to inspect and replay
- failure handling must be explicit, not hidden

## Recommended Architecture

Recommended layers:

1. thin skill
2. CLI commands
3. orchestration core
4. participant adapter layer
5. external bridge CLIs or local participant CLIs

### Why This Layering

This layering keeps the product small and stable:

- the skill only turns user intent into CLI calls
- the CLI defines user-visible behavior and arguments
- the orchestration core owns roundtable flow, synthesis, and output decisions
- adapters isolate subprocess invocation details
- bridges remain the source of truth for single-model thread/session behavior

This avoids two failure modes:

- copying bridge logic into the orchestrator
- overbuilding a generic framework before real usage proves it is needed

## Boundary of Responsibility

### What `codex-roundtable` Owns

- topic intake
- session identity for a roundtable discussion context
- participant selection
- participant prompt construction
- one-round parallel dispatch
- response normalization
- moderator synthesis
- stop conditions
- roundtable-level locking
- artifact generation
- diagnostics for orchestrator-level health

### What Bridge Projects Own

- participant-specific CLI invocation contract
- participant thread/session continuation
- participant-specific state layout
- participant-specific lock behavior
- participant-specific error translation

### What `codex-roundtable` Must Not Do

- import bridge internals as a private API dependency
- store or mutate bridge-owned state directly
- recreate Claude or Opencode transport logic
- become a provider/plugin framework in v1

## Relationship to `codex2claude` and `codex2opencode`

`codex-roundtable` is a sibling product, not a parent product and not a shared core module.

Relationship model:

- `codex2claude` remains a standalone local bridge from Codex to Claude
- `codex2opencode` remains a standalone local bridge from Codex to Opencode
- `codex-roundtable` sits above those products and orchestrates them

The orchestrator should depend on stable CLI contracts, not on internal Python modules from those bridges.

This keeps version boundaries explicit and allows each bridge to evolve independently as long as the CLI contract remains compatible.

## Adapter Strategy

v1 should use a minimal participant adapter layer.

Recommended contract:

```python
{
    "participant_id": "claude",
    "status": "success" | "timeout" | "error",
    "response": "...",
    "duration_ms": 1234,
    "error_detail": None,
}
```

Input contract:

- prompt
- workspace root
- participant thread name or binding
- timeout

### Why Adapters Are Recommended

Direct shell calls scattered across orchestration code will become fragile quickly.

A very small adapter layer provides:

- one place to invoke each participant
- one place to normalize subprocess failures
- one place to attach participant metadata

### Why v1 Must Keep Adapters Small

The adapter layer must not become:

- a plugin system
- a provider registry framework
- a template-driven transport abstraction

In v1, a small number of explicit adapter functions is preferred over generalized extension machinery.

## Session, Topic, Thread, and Run Model

v1 should distinguish the following concepts.

### Topic

The user-provided discussion subject. This is the content under review.

Examples:

- "Should we split bridge and orchestrator repos?"
- "Review this architecture plan"

### Roundtable Session

A reusable discussion context keyed by:

- canonical workspace root
- user-visible session name or topic name

This session is the continuity anchor for repeated roundtable use.

### Participant Thread Binding

Each roundtable session stores the participant-specific thread identity needed to continue participant context across repeated runs.

Examples:

- Claude thread binding for session `architecture`
- Opencode thread binding for session `architecture`

These bindings are roundtable metadata only. The actual participant-owned session state remains inside the bridge or participant CLI.

### Run

A single invocation of `codex-roundtable discuss`.

Each run is atomic from the roundtable point of view:

- start
- collect participant responses
- synthesize or fail
- write artifacts

v1 does not resume a failed run.

### Round

An internal discussion phase inside a run.

v1 has exactly one participant round, but the artifact model may still store a `rounds` array so future extension does not require output redesign.

## Continuity Model

v1 should support session continuity, but not failed-run recovery.

That means:

- repeated `discuss` calls in the same roundtable session may continue participant context
- if a run crashes midway, the run is not resumed
- instead, the tool writes the failure state it has and the user reruns

This gives the product useful continuity without introducing a complex recovery state machine.

Participant thread bindings should expire so context cannot grow without bound.

Recommended default policy:

- expire after 7 days of inactivity, or
- expire after 10 runs,

whichever comes first.

## Flow Design

### v1 Discussion Flow

1. resolve canonical workspace root
2. resolve or create roundtable session key
3. acquire non-blocking lock for that session
4. load session metadata and participant bindings
5. build participant-specific prompts
6. dispatch participant calls in parallel
7. normalize participant results
8. if at least one participant succeeded:
   - run moderator synthesis
9. if all participants failed:
   - write failed artifact
   - exit non-zero
10. write run artifact and append log events
11. update roundtable session metadata and participant bindings
12. print concise human summary

### Moderator Role in v1

Codex is fixed as moderator and final synthesizer.

Reasons:

- it reduces architectural surface area
- it keeps testing finite
- it avoids moderator-configuration complexity
- it uses the already stable Codex control point

### Participant Prompt Construction

This is core orchestration logic and should stay simple in v1.

Recommended v1 strategy:

- hardcode prompt construction in Python
- do not introduce template engines
- do not introduce YAML-driven prompt configuration

Example design direction:

- Claude prompt emphasizes review quality, correctness, maintainability
- Opencode prompt emphasizes implementation practicality and engineering feasibility

The exact text can evolve, but the mechanism should remain hardcoded in v1.

## Single-Round vs Multi-Round

The recommended stable v1 scope is single-round only.

v1 behavior:

- one participant response round
- one moderator synthesis step
- stop

Why this is the right v1 boundary:

- simpler stop conditions
- simpler tests
- simpler artifacts
- easier failure handling
- lower risk of accidental framework growth

Automatic follow-up rounds should be deferred until real usage proves they are worth the added complexity.

## Stop Conditions

v1 stop condition should be fixed and explicit:

- stop after one participant round plus one synthesis step

There should be no LLM-driven decision about whether to continue in v1.

Failure policy:

- if one or more participants succeed, produce synthesis and mark output as degraded when needed
- if all participants fail, exit non-zero and write a structured failed artifact without fake synthesis

## Concurrency Model

The concurrency model should be narrow and predictable.

### Parallelism

- participant calls in the same round run in parallel
- moderator synthesis runs serially after participant collection

### Locking

Locking should be per roundtable session key:

- the same session cannot run two `discuss` invocations concurrently
- different sessions can run concurrently

Recommended locking behavior:

- non-blocking or short-timeout acquisition
- lock acquisition timeout around 5 seconds
- stale lock handling for long-abandoned locks, with warning output

Recommended stale lock threshold:

- 10 minutes

## Error and Failure Model

Participant failure is a normal operating case, not an exceptional edge case.

v1 should explicitly support:

- participant timeout
- participant CLI missing
- participant invocation exit failure
- malformed participant output
- session lock conflict
- corrupted roundtable session state

Behavior expectations:

- record structured failure information
- continue with partial success when possible
- fail clearly when synthesis has no usable input
- never silently repair in ways the user cannot inspect

## Persistence Model

v1 should use local files only.

Recommended state root:

```text
~/.codex/codex-roundtable/
  sessions/
  runs/
  logs/
```

Suggested structure:

- `sessions/<session_key>.json`
  current roundtable session metadata and participant thread bindings
- `sessions/<session_key>.lock`
  lock file for session exclusion
- `runs/<session_key>/<run_id>.json`
  structured run artifact
- `runs/<session_key>/<run_id>.md`
  human-readable rendering
- `logs/roundtable.log`
  append-only JSONL log

Session writes and artifact writes should use temp-file plus replace semantics.

## Output Format Design

v1 should produce:

- JSON artifact for machine reading and audit
- Markdown rendering for human consumption

Stdout should print a concise summary by default.

Recommended JSON shape:

```json
{
  "version": "1.0",
  "run_id": "rt_20260328_xxx",
  "session_key": "sha256...",
  "workspace_root": "/path/to/repo",
  "session_name": "architecture",
  "topic": "Should we split bridge and orchestrator repos?",
  "moderator": "codex",
  "participants": ["claude", "opencode"],
  "status": "ok",
  "started_at": "2026-03-28T00:00:00Z",
  "ended_at": "2026-03-28T00:00:03Z",
  "rounds": [
    {
      "round_index": 1,
      "responses": [
        {
          "participant_id": "claude",
          "status": "success",
          "duration_ms": 1200,
          "response": "..."
        },
        {
          "participant_id": "opencode",
          "status": "timeout",
          "duration_ms": 60000,
          "error_detail": "timed out"
        }
      ]
    }
  ],
  "synthesis": {
    "consensus": ["..."],
    "disagreements": ["..."],
    "risks": ["..."],
    "recommendation": "...",
    "confidence": "medium"
  },
  "metadata": {
    "degraded": true,
    "bridge_versions": {
      "codex2claude": "0.x.x",
      "codex2opencode": "0.x.x"
    }
  }
}
```

The Markdown rendering should be generated from the JSON data model, not maintained independently.

## Recommended v1 Command Surface

Recommended commands:

- `discuss`
- `status`
- `show`
- `doctor`
- `forget`
- `gc`

### `discuss`

Core command. Starts one roundtable run.

Responsibilities:

- accept topic input
- resolve session
- invoke participants
- synthesize output
- write artifacts

### `status`

Shows current session metadata and recent state summary.

### `show`

Reads a saved run artifact and displays it in JSON or Markdown form.

### `doctor`

Diagnoses orchestrator and participant environment health.

### `forget`

Deletes roundtable session state and participant thread bindings for the selected session.

It should not delete historical run artifacts by default.

### `gc`

Removes old run artifacts, old locks, and expired session state according to retention policy.

Recommended retention should be explicit and documented.

## Diagnostics Design

`doctor` should exist in v1.

Minimum checks:

- Python version compatibility
- state root path resolution
- writable state directories
- bridge or participant CLI availability
- participant version visibility when supported
- session-state readability for selected session

Optional lightweight smoke checks may be supported when safe, but they must be clearly documented as potentially invoking real participant calls.

## Repo Structure Recommendation

Recommended repository layout:

```text
codex-roundtable/
  README.md
  CONTRIBUTING.md
  AGENTS.md
  ARCHITECTURE.md
  DEVELOPMENT.md
  LICENSE
  pyproject.toml
  skills/
    codex-roundtable/
      SKILL.md
  orchestrator/
    codex_roundtable/
      __init__.py
      __main__.py
      cli.py
      version.py
      errors.py
      models.py
      paths.py
      logging_utils.py
      session_store.py
      locking.py
      participants.py
      moderator.py
      orchestrator.py
      rendering.py
      diagnostics.py
  tests/
    test_discuss_flow_mock.py
    test_participant_adapters.py
    test_session_store.py
    test_locking.py
    test_failures.py
    test_artifacts.py
    test_doctor.py
    test_cli_smoke.py
    test_skill_docs.py
    test_package_metadata.py
    test_real_roundtable_smoke.py
  docs/
    roadmaps/
    superpowers/
```

This mirrors the hygiene of `codex2claude` while using names that reflect orchestrator responsibilities.

## Skill Design

The skill must remain thin.

The skill should:

- recognize high-signal roundtable intents
- collect the user topic
- choose default or named session mode
- invoke `codex-roundtable discuss`
- surface stdout and stderr clearly

The skill should not:

- manage session files
- build participant prompts itself
- retry participant calls
- parse participant protocol internals

Recommended high-signal trigger examples:

- "roundtable 一下这个架构"
- "让 Claude 和 Opencode 一起评审"
- "让 cc 和 opencode 都给意见"
- "做一个多方 review"
- "multi-model review this"
- "use the codex-roundtable skill"

## Testing Strategy

v1 should be tested as a stable CLI tool, not as a prototype.

Recommended test layers:

### Unit Tests

- session key generation
- participant thread binding expiry
- state persistence
- lock behavior
- rendering
- error mapping

### Mock Orchestration Tests

- both participants succeed
- one participant fails and synthesis degrades
- both participants fail and run exits non-zero
- malformed participant output
- session corruption handling

### Concurrency Tests

- same session lock conflict
- different sessions may run concurrently

### Artifact Tests

- JSON artifact shape
- Markdown rendering shape
- failed artifact generation
- degraded artifact generation

### Diagnostic Tests

- missing participant CLI
- unreadable session state
- incompatible environment

### Real Smoke Tests

Opt-in real end-to-end tests should exist for environments where participant CLIs are installed and authenticated.

## Documentation System

The documentation set should exist from day 1:

- `README.md`
- `CONTRIBUTING.md`
- `AGENTS.md`
- `ARCHITECTURE.md`
- `DEVELOPMENT.md`

Recommended responsibilities:

### README.md

- project purpose
- install
- command usage
- examples
- troubleshooting
- doctor usage
- compatibility matrix

### CONTRIBUTING.md

- setup
- test commands
- release checklist
- documentation update expectations

### AGENTS.md

- project summary
- boundaries
- invariants
- common commands
- agent guidance

### ARCHITECTURE.md

- system layers
- flow
- state model
- adapter contract
- locking
- failure model

### DEVELOPMENT.md

- local setup
- test matrix
- smoke commands
- debugging guidance
- state path layout

## Release Strategy

`codex-roundtable` should ship as its own package with its own CI and release lifecycle.

Recommended release model:

- independent GitHub repository
- independent PyPI package
- test workflow on push and pull request
- tag-driven release workflow
- packaging checks before release

The project should document and validate a compatibility matrix for supported bridge versions.

This is important because the orchestrator depends on bridge CLI contracts remaining compatible across versions.

## Most Recommended v1 Scope

The most recommended stable v1 includes:

- standalone local CLI package
- fixed Codex moderator
- fixed Claude and Opencode participants
- one participant round in parallel
- one final synthesis step
- session continuity
- no failed-run resume
- JSON and Markdown artifacts
- `discuss/status/show/doctor/forget/gc`
- thin skill
- complete documentation set
- CI and release pipeline

## Features That Must Be Delayed

The following should be delayed until after v1 adoption proves they are necessary:

- automatic second-round questioning
- configurable moderator
- arbitrary participant plugins
- generic provider registries
- complex prompt templating
- remote coordination service
- database persistence
- GUI or browser interface
- recovery of partially completed runs

## Final Recommendation

`codex-roundtable` v1 should be built as a narrow, reliable orchestration product.

It should not try to be a universal multi-agent platform.

The right first release is:

- local
- deterministic
- auditable
- bridge-reuse-first
- single-round
- diagnostics-rich

That gives a stable foundation that can later expand only where real usage demands it.

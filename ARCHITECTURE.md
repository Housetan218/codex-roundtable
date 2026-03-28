# Architecture

## Scope

`codex-roundtable` is a standalone CLI orchestrator that runs a single moderated round and
persists auditable artifacts. It is intentionally thin and stdlib-first.

## Layering

1. CLI layer (`cli.py`)
   Parses commands and arguments, maps failures to exit codes, and prints outputs.
2. Orchestration layer (`orchestrator.py`)
   Runs one round, coordinates lock/session/artifact lifecycle, and drives participants.
3. Participant adapter layer (`participants.py`)
   Builds bridge CLI commands and normalizes subprocess results.
4. Moderator layer (`moderator.py`)
   Builds fixed participant prompts and emits conservative synthesis.
5. Persistence and runtime support (`paths.py`, `session_store.py`, `locking.py`, `diagnostics.py`)
   Resolves paths, performs atomic JSON writes/reads, provides lock primitives, and doctor checks.

## End-to-End Flow (`discuss`)

1. Resolve and validate `workspace`, `session`, `participants`, and timeout.
2. Derive `session_key = sha256(workspace_root + session_name)[:24]`.
3. Acquire exclusive session lock (`sessions/<session_key>/session.lock`).
4. Load or initialize session state (`session.json`).
5. Build participant prompts with fixed moderator rules.
6. Invoke participants in parallel threads via bridge CLIs.
7. Build run artifact with ordered participant responses.
8. Produce conservative synthesis from successful responses.
9. Persist JSON and Markdown artifacts.
10. Update session bindings and append JSONL logs.
11. Release lock and print concise stdout summary.

## Session Model

Session continuity is persisted per derived `session_key`.

- `session_name` and `workspace_root` identify logical continuity.
- Per-participant binding tracks:
  `participant_id`, `thread_name`, `last_used_at`, and `run_count`.
- Thread names are stable defaults (`rt-<session_key>-<participant_id>`) for supported bridges.

## Participant Adapters

v1 participants:

- `claude` -> `codex2claude ask --prompt ... --workspace ... [--thread ...] --timeout ...`
- `opencode` -> `codex2opencode ask --prompt ... --workspace ... [--thread ...] --timeout ...`

Bridge repos and bridge internals are outside this codebase by design.

## Locking And Concurrency

- Locking uses file-based non-blocking `fcntl.flock`.
- Lock conflicts fail fast with domain-specific errors.
- Stale lock age is inspected and reported in conflict messages when applicable.
- `gc` avoids deleting data for currently locked sessions.

## Persisted Artifacts

Default root: `~/.codex/codex-roundtable` (`CODEX_ROUNDTABLE_HOME` override supported).

- Sessions: `sessions/<session_key>/session.json`
- Run artifacts: `runs/<session_key>/<run_id>.json` and `.md`
- Logs: JSONL append-only files under `logs/sessions/` and `logs/runs/`

Artifacts include raw participant-attributed responses and explicit synthesis fields to support
auditability.

## Failure Model

- Domain errors map to stable exit codes (`errors.py`).
- `doctor` reports missing bridges and state health in machine-readable JSON.
- If all participants fail, artifact persistence still occurs before process exits non-zero.
- `forget` removes session state and lock file but intentionally preserves historical run artifacts.

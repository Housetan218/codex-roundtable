# Architecture

## Scope

`codex-roundtable` is a standalone CLI orchestrator that runs one initial moderated round and one
optional second round, then persists auditable artifacts. It is intentionally thin and stdlib-first.

## Layering

1. CLI layer (`cli.py`)
   Parses commands and arguments, maps failures to exit codes, and prints outputs.
2. Orchestration layer (`orchestrator.py`)
   Runs one initial round plus one bounded optional follow-up round, coordinates
   lock/session/artifact lifecycle, and drives participants.
3. Participant adapter layer (`participants.py`)
   Builds bridge CLI commands and normalizes subprocess results.
4. Moderator layer (`moderator.py`)
   Builds fixed participant prompts and emits conservative synthesis.
5. Persistence and runtime support (`paths.py`, `session_store.py`, `locking.py`, `diagnostics.py`)
   Resolves paths, performs atomic JSON writes/reads, provides lock primitives, and doctor checks.

## End-to-End Flow (`discuss`)

1. Resolve and validate `workspace`, `session`, `participants`, and timeout.
2. Honor `follow_up_once` only when `--follow-up-once` is set.
3. Derive `session_key = sha256(workspace_root + session_name)[:24]`.
4. Acquire exclusive session lock (`sessions/<session_key>/session.lock`).
5. Load or initialize session state (`session.json`).
6. Build round-one participant prompts with fixed moderator rules.
7. Invoke participants in parallel threads via bridge CLIs.
8. If enabled, derive one bounded follow-up prompt from successful round-one responses only.
9. Reuse the same participant thread names for successful participants in the optional second round.
10. Build run artifact with ordered per-round responses.
11. Produce conservative synthesis from the latest successful round.
12. Persist JSON and Markdown artifacts.
13. Update session bindings and append JSONL logs.
14. Release lock and print concise stdout summary.

## Session Model

Session continuity is persisted per derived `session_key`.

- `session_name` and `workspace_root` identify logical continuity.
- Per-participant binding tracks:
  `participant_id`, `thread_name`, `last_used_at`, and `run_count`.
- Thread names are stable defaults (`rt-<session_key>-<participant_id>`) for supported bridges.
- If a second round runs, it reuses the same binding and thread name for that participant.

## Participant Adapters

v1 participants:

- `claude` -> `codex2claude ask --prompt ... --workspace ... [--thread ...] --timeout ...`
- `opencode` -> `codex2opencode ask --prompt ... --workspace ... [--thread ...] --timeout ...`

Bridge repos and bridge internals are outside this codebase by design. Roundtable owns discussion
flow only; single-participant requests should route directly to bridge skills and CLIs.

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
auditability. v2.1 artifacts include `version`, `follow_up_enabled`, `follow_up_reason`,
`stop_reason`, and per-round `prompt_role`.

## Failure Model

- Domain errors map to stable exit codes (`errors.py`).
- `doctor` reports missing bridges and state health in machine-readable JSON.
- If all participants fail, artifact persistence still occurs before process exits non-zero.
- If the optional second round fully fails after a successful first round, the run degrades but the
  round-one result still persists with `stop_reason=follow_up_failed`.
- `forget` removes session state and lock file but intentionally preserves historical run artifacts.

## Stop Conditions

- `round_one_complete`: follow-up disabled and at least one participant succeeded.
- `follow_up_not_needed`: follow-up enabled, but no bounded second round was justified.
- `follow_up_complete`: the second round ran and produced at least one successful response.
- `follow_up_failed`: the second round ran, but all follow-up participants failed.
- `all_participants_failed`: no participant succeeded in round one.

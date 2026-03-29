# Changelog

## 0.2.0 - 2026-03-29

- Add one optional bounded follow-up round to `codex-roundtable discuss` via
  `--follow-up-once`.
- Keep participant scope fixed to `claude` and `opencode` while reusing existing
  bridge CLIs instead of reimplementing bridge logic.
- Persist v2.1 artifact fields for auditability:
  `follow_up_enabled`, `follow_up_reason`, `stop_reason`, and `rounds[].prompt_role`.
- Render round-aware markdown output and align stdout summary counts with the
  latest successful synthesis round.
- Document explicit skill routing rules:
  single-participant requests do not trigger roundtable; explicit multi-participant
  requests do.
- Add local skill-install guidance for `~/.codex/skills/codex-roundtable`.
- Verify release with unit tests, packaging checks, bridge diagnostics, and a real
  `--follow-up-once` smoke run.

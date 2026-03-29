# codex-roundtable v2.1 Follow-Up Design

## Overview

`codex-roundtable` v2.1 is a narrow, skill-driven enhancement to the stable v1 orchestrator.

The goal is not to broaden the product into a multi-model platform. The goal is to make the
roundtable skill feel more like an actual moderated discussion while preserving the existing
boundaries:

- local-only
- CLI-first
- bridge-reuse-first
- thin skill
- fixed participant set
- stable, auditable outputs

v2.1 adds one new orchestration capability:

- an optional second round of targeted follow-up questions

This second round is strictly bounded:

- it must be explicitly enabled
- it can happen at most once
- it only follows up on first-round disagreement or ambiguity
- it does not introduce free-form debate loops

## Product Goal

The v2.1 workflow should be:

1. user provides a topic
2. Codex asks Claude and Opencode for first-round viewpoints
3. Codex inspects first-round responses
4. if follow-up is disabled:
   - stop and synthesize exactly as v1
5. if follow-up is enabled:
   - Codex generates one targeted follow-up prompt per participant
   - Claude and Opencode each answer one second-round prompt
   - Codex synthesizes across both rounds

This improves the skill use case from:

- "ask both models and summarize"

to:

- "ask both models, optionally clarify disagreement once, then summarize"

## Scope

### In Scope

- one new `discuss` option: `--follow-up-once`
- support for up to two rounds inside one run
- fixed follow-up generation rules
- persisted artifact updates for second-round auditability
- rendering updates for round-aware output
- skill trigger guidance for explicit follow-up intent
- documentation updates for the new flow

### Out of Scope

- automatic unlimited multi-round debate
- free-form moderator loops
- retry/resume machinery
- configurable participant registry
- new transport adapters
- review/compare mode system
- new top-level commands
- GUI, web product, or remote service behavior

## Boundary of Responsibility

### What v2.1 Changes Inside `codex-roundtable`

- orchestration flow may run a second participant round
- moderator layer may generate follow-up prompts
- artifact schema records up to two rounds plus stop reason
- rendering explains whether follow-up occurred

### What Remains Unchanged

- bridges still own participant-specific session/state/locking/error translation
- participants remain fixed to `claude` and `opencode`
- the skill remains a thin CLI router
- roundtable still owns session continuity, artifact generation, and roundtable-level locking

## Skill Trigger Design

The skill must continue to distinguish between:

- single-participant requests
- true roundtable requests

### Must Trigger `codex-roundtable`

Examples:

- "圆桌会议一下这个方案"
- "让 cc 和 oc 一起讨论"
- "让 Claude 和 Opencode 一起评审"
- "做一个多方 review"
- "如果有分歧再追问一轮"

### Must Not Trigger `codex-roundtable`

Examples:

- "问问 cc"
- "让 oc 看一下"
- "Claude 怎么看"
- "给 cc review 一下"
- "给 opencode 看看"

Rule:

- single-participant intent must route to the corresponding bridge skill
- roundtable requires explicit multi-participant intent or explicit roundtable wording

## CLI Surface

v2.1 keeps the command surface narrow.

### Existing Command

```bash
codex-roundtable discuss --topic "<topic>" --workspace "$PWD" --session "<name>"
```

### New v2.1 Option

```bash
codex-roundtable discuss \
  --topic "<topic>" \
  --workspace "$PWD" \
  --session "<name>" \
  --follow-up-once
```

No other new top-level commands are recommended for v2.1.

## Flow Design

### v1 Flow

1. build first-round participant prompts
2. run Claude and Opencode in parallel
3. synthesize first-round results
4. stop

### v2.1 Flow With `--follow-up-once`

1. build first-round participant prompts
2. run Claude and Opencode in parallel
3. normalize first-round responses
4. if no successful first-round responses:
   - write failed artifact
   - stop as failure
5. if follow-up is disabled:
   - synthesize first-round results
   - stop
6. if follow-up is enabled:
   - derive follow-up reason from successful first-round responses
   - build one follow-up prompt per successful participant
   - run successful participants in parallel for round two
   - normalize second-round responses
   - synthesize using both rounds
   - stop

### Follow-Up Eligibility

Follow-up should be attempted only when all of these are true:

- `--follow-up-once` is enabled
- at least one participant succeeded in round one
- successful first-round responses are not substantially convergent

Recommended v2.1 convergence rule:

- if all successful participants recommend materially the same action and do not surface a clear
  unresolved risk or disagreement, skip follow-up

If follow-up is not needed, the run should stop after round one and record:

- `stop_reason = "follow_up_not_needed"`

## Follow-Up Generation Rules

v2.1 should use one fixed, conservative follow-up template in Python.

It should not:

- let the model decide arbitrary next steps
- use a prompt-template framework
- implement issue classification logic
- create participant-to-participant debate transcripts

Recommended template direction:

- include the original topic
- include a short, participant-attributed digest of first-round responses
- ask each successful participant to:
  - restate their position briefly
  - clarify the single most important reason for that position
  - state what evidence or condition would change their recommendation

Example follow-up direction:

- "Here are the first-round positions from this roundtable. Briefly clarify your recommendation,
  the strongest reason behind it, and the condition under which you would change your view."

`follow_up_reason` should remain simple and finite. Recommended values:

- `clarify_difference`
- `clarify_risk`
- `clarify_recommendation`

## Synthesis Model

v2.1 should remain conservative and auditable.

The final synthesis still returns:

- `consensus`
- `disagreements`
- `risks`
- `recommendation`
- `confidence`

For v2.1, the synthesis should only be aware of:

- whether a follow-up round occurred

It may mention in prose whether disagreement remained after follow-up, but v2.1 should not add
extra comparison logic or new synthesis fields for this.

## Stop Conditions

v2.1 stop conditions must remain fixed and explicit:

- stop after round one when follow-up is not enabled
- stop after round one when follow-up is enabled but not needed
- stop after round two when follow-up occurred
- never run a third round

Recommended artifact `stop_reason` values:

- `round_one_complete`
- `follow_up_not_needed`
- `follow_up_complete`
- `all_participants_failed`

## Failure Model

v2.1 should preserve the explicit failure behavior from v1.

### Round One Failure

- if all participants fail in round one:
  - write failed artifact
  - exit non-zero

### Round Two Failure

- if follow-up round is attempted and all round-two follow-up calls fail:
  - do not fail the run if round one already had success
  - preserve degraded status
  - synthesize from usable data
  - record that follow-up was attempted but unsuccessful
  - return exit code `0` as degraded success

Recommended stop reason:

- `follow_up_failed`

This keeps v2.1 stable and useful without introducing retry machinery.

## Session Continuity

v2.1 should keep the same session continuity model as v1.

- session key remains derived from workspace root + session name
- participant thread bindings remain stable inside a roundtable session
- round-two calls in the same run reuse the same participant thread binding as round one

No new session continuity concepts are needed.

## Artifact Design

v2.1 should introduce a small schema revision.

Recommended top-level additions:

```json
{
  "version": "2.1",
  "follow_up_enabled": true,
  "follow_up_reason": "disagreement_on_rollout_risk",
  "stop_reason": "follow_up_complete"
}
```

Recommended `rounds` shape:

```json
[
  {
    "round_index": 1,
    "prompt_role": "initial",
    "responses": [ ... ]
  },
  {
    "round_index": 2,
    "prompt_role": "follow_up",
    "responses": [ ... ]
  }
]
```

The artifact must remain easy to read and replay.

Backward compatibility requirement:

- v1 artifacts remain valid historical records
- v2.1 readers should tolerate missing follow-up fields when reading older artifacts

## Rendering Design

Markdown and concise stdout should reflect follow-up behavior without becoming verbose.

Recommended behavior:

- indicate whether follow-up was enabled
- indicate whether follow-up actually occurred
- display round-one and round-two responses separately
- include stop reason in markdown
- keep stdout summary short

Example stdout summary direction:

- `topic=... status=ok rounds=2 stop_reason=follow_up_complete recommendation=...`

## Testing Strategy

v2.1 should add targeted tests rather than broad new infrastructure.

### Required Unit / Mock Flow Tests

- `discuss` without `--follow-up-once` preserves v1 behavior
- `discuss --follow-up-once` runs round two when follow-up is needed
- `discuss --follow-up-once` stops after round one when follow-up is not needed
- round-two participant failures degrade but do not fail the whole run when round one succeeded
- round-two calls reuse the same thread binding as round one
- artifact includes `follow_up_enabled`, `follow_up_reason`, `stop_reason`, and two rounds when applicable
- mock tests should assert that the same participant thread binding is passed to both round-one and
  round-two bridge CLI calls inside one run

### Rendering / CLI Tests

- markdown includes explicit round grouping
- concise summary includes round count and stop reason
- skill/docs mention follow-up option

## Documentation Updates

The following docs must be updated in v2.1:

- `README.md`
- `ARCHITECTURE.md`
- `DEVELOPMENT.md`
- `skills/codex-roundtable/SKILL.md`

They should document:

- the new `--follow-up-once` option
- the fact that it is optional and bounded to one extra round
- the hard rule that single-participant requests do not trigger roundtable

## Recommended Release Shape

v2.1 should be one small release, not a broad v2 platform step.

Why:

- the scope is tightly bounded
- the user intent is specifically skill-centric
- the codebase is already stable enough to accept one narrow orchestration enhancement
- splitting this into too many micro-releases would add overhead without enough benefit

## Summary

The recommended v2.1 scope is:

- add exactly one optional second round
- keep participant set fixed
- keep the skill thin
- avoid new framework concepts
- preserve explicit, auditable outputs

This is the smallest change that materially improves the roundtable skill while preserving the
product boundaries that made v1 stable.

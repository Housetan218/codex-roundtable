"""Artifact renderers for markdown and concise stdout output."""

from collections import Counter
from typing import Any


def render_artifact_markdown(artifact: dict[str, Any]) -> str:
    """Render a run artifact dictionary into deterministic markdown."""
    topic = _string_field(artifact, "topic", fallback="(unknown topic)")
    status = _string_field(artifact, "status", fallback="unknown")
    participants = _participants(artifact)
    synthesis = artifact.get("synthesis")

    lines: list[str] = [
        "# Codex Roundtable Artifact",
        "",
        f"**Topic:** {topic}",
        f"**Status:** {status}",
        "",
        "## Participants",
    ]
    if participants:
        for participant in participants:
            participant_id = _string_field(participant, "participant_id", fallback="unknown")
            participant_status = _string_field(participant, "status", fallback="unknown")
            lines.append(f"- {participant_id} ({participant_status})")
    else:
        lines.append("- None")

    lines.extend(["", "## Round Responses"])
    if participants:
        for participant in participants:
            participant_id = _string_field(participant, "participant_id", fallback="unknown")
            response = _string_field(participant, "response", fallback="(no response)")
            if not response.strip():
                response = "(no response)"
            lines.extend([f"### {participant_id}", response, ""])
    else:
        lines.extend(["No participant responses available.", ""])

    if isinstance(synthesis, dict):
        lines.extend(
            [
                "## Consensus",
                *_render_list(synthesis.get("consensus")),
                "",
                "## Disagreements",
                *_render_list(synthesis.get("disagreements")),
                "",
                "## Risks",
                *_render_list(synthesis.get("risks")),
                "",
                "## Recommendation",
                _string_field(synthesis, "recommendation", fallback="(none)"),
                "",
                "## Confidence",
                _string_field(synthesis, "confidence", fallback="unknown"),
            ]
        )
    else:
        lines.extend(
            [
                "## Synthesis",
                "No synthesis was produced for this artifact.",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def render_artifact_stdout_summary(artifact: dict[str, Any]) -> str:
    """Render a concise single-line stdout summary for a run artifact."""
    topic = _string_field(artifact, "topic", fallback="(unknown topic)")
    status = _string_field(artifact, "status", fallback="unknown")
    participants = _participants(artifact)
    status_counts = Counter(_string_field(item, "status", fallback="unknown") for item in participants)

    if status == "failed":
        return (
            f"topic={topic} status={status} "
            f"No participant succeeded (success={status_counts.get('success', 0)})."
        )

    ordered_statuses = sorted(status_counts)
    counts_fragment = " ".join(
        f"{participant_status}={status_counts[participant_status]}"
        for participant_status in ordered_statuses
    )
    if not counts_fragment:
        counts_fragment = "participants=0"

    recommendation = _recommendation(artifact)
    if recommendation:
        return f"topic={topic} status={status} {counts_fragment} recommendation={recommendation}"
    return f"topic={topic} status={status} {counts_fragment}"


def _participants(artifact: dict[str, Any]) -> list[dict[str, Any]]:
    raw_participants = artifact.get("participants")
    if not isinstance(raw_participants, list):
        return []
    participants: list[dict[str, Any]] = []
    for item in raw_participants:
        if isinstance(item, dict):
            participants.append(item)
    return participants


def _render_list(value: Any) -> list[str]:
    if not isinstance(value, list) or not value:
        return ["- (none)"]
    lines: list[str] = []
    for item in value:
        text = str(item).strip()
        if text:
            lines.append(f"- {text}")
    return lines or ["- (none)"]


def _recommendation(artifact: dict[str, Any]) -> str | None:
    synthesis = artifact.get("synthesis")
    if not isinstance(synthesis, dict):
        return None
    recommendation = str(synthesis.get("recommendation", "")).strip()
    return recommendation or None


def _string_field(payload: dict[str, Any], key: str, fallback: str) -> str:
    value = payload.get(key)
    if value is None:
        return fallback
    rendered = str(value).strip()
    return rendered if rendered else fallback

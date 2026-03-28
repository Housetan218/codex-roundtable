"""Prompting and conservative synthesis helpers for the fixed Codex moderator."""

from typing import Any


def build_participant_prompt(participant_id: str, topic: str) -> str:
    """Build a participant-specific review prompt for a discussion topic."""
    if participant_id == "claude":
        return (
            "Review the following topic with emphasis on correctness, "
            "maintainability, and long-term design quality.\n\n"
            f"Topic:\n{topic}"
        )
    if participant_id == "opencode":
        return (
            "Review the following topic with emphasis on implementation feasibility, "
            "execution risk, and engineering tradeoffs.\n\n"
            f"Topic:\n{topic}"
        )
    raise ValueError(f"Unsupported participant: {participant_id}")


def synthesize_successful_responses(
    successful_payloads: list[dict[str, Any]],
) -> dict[str, list[str] | str]:
    """Produce a conservative, auditable synthesis from successful participant payloads."""
    points = _participant_points(successful_payloads)
    if not points:
        raise ValueError("No successful participant responses available for synthesis")

    if len(points) == 1:
        participant_id, response = points[0]
        return {
            "consensus": [],
            "disagreements": [f"{participant_id}: {response}"],
            "risks": [
                "Only one successful participant response was available; "
                "cross-participant confidence is limited."
            ],
            "recommendation": (
                "Use the available participant guidance as input, then perform manual review "
                "before committing to a decision."
            ),
            "confidence": "low",
        }

    participants = ", ".join(participant_id for participant_id, _ in points)
    return {
        "consensus": [
            f"Multiple successful participants provided input ({participants}); "
            "shared support should be confirmed manually."
        ],
        "disagreements": [f"{participant_id}: {response}" for participant_id, response in points],
        "risks": [
            "No semantic fusion was performed; participant outputs are listed verbatim for auditability."
        ],
        "recommendation": (
            "Compare participant-attributed points directly and choose options that satisfy both "
            "correctness and implementation feasibility constraints."
        ),
        "confidence": "medium",
    }


def _participant_points(payloads: list[dict[str, Any]]) -> list[tuple[str, str]]:
    points: list[tuple[str, str]] = []
    for payload in payloads:
        if payload.get("status") != "success":
            continue
        participant_id = str(payload.get("participant_id", "")).strip()
        response = str(payload.get("response", "")).strip()
        if not participant_id or not response:
            continue
        points.append((participant_id, response))
    points.sort(key=lambda item: (item[0], item[1]))
    return points

"""Shared data models used by the orchestrator runtime."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class ParticipantBinding:
    participant_id: str
    thread_name: str | None
    last_used_at: str | None
    run_count: int = 0


@dataclass(slots=True)
class SessionState:
    session_id: str
    participants: list[ParticipantBinding] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

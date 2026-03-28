"""Persistence helpers for session state and run artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import RoundtableStateCorruptionError
from .models import ParticipantBinding, RoundtableRunArtifact, RoundtableSession


def _atomic_write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    temp_path.replace(path)


def _load_json(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RoundtableStateCorruptionError(f"Invalid JSON in state file: {path}") from exc
    if not isinstance(data, dict):
        raise RoundtableStateCorruptionError(f"Expected JSON object in state file: {path}")
    return data


def _parse_participant_bindings(
    value: Any,
    path: Path,
) -> list[ParticipantBinding]:
    if not isinstance(value, list):
        raise RoundtableStateCorruptionError(
            f"participant_bindings must be a list in state file: {path}"
        )
    parsed: list[ParticipantBinding] = []
    for item in value:
        if not isinstance(item, dict):
            raise RoundtableStateCorruptionError(
                f"participant_bindings must contain objects in state file: {path}"
            )
        try:
            parsed.append(
                ParticipantBinding(
                    participant_id=item["participant_id"],
                    thread_name=item["thread_name"],
                    last_used_at=item["last_used_at"],
                    run_count=item.get("run_count", 0),
                )
            )
        except (KeyError, TypeError) as exc:
            raise RoundtableStateCorruptionError(
                f"Invalid participant binding in state file: {path}"
            ) from exc
    return parsed


def save_session(path: Path, session: RoundtableSession) -> None:
    _atomic_write(path, session.to_dict())


def load_session(path: Path) -> RoundtableSession:
    data = _load_json(path)
    try:
        participant_bindings = _parse_participant_bindings(
            data.get("participant_bindings", []),
            path,
        )
        return RoundtableSession(
            session_key=data["session_key"],
            workspace_root=data["workspace_root"],
            session_name=data["session_name"],
            created_at=data["created_at"],
            last_used_at=data["last_used_at"],
            participant_bindings=participant_bindings,
        )
    except (KeyError, TypeError) as exc:
        raise RoundtableStateCorruptionError(f"Invalid session state in file: {path}") from exc


def save_run_artifact(path: Path, artifact: RoundtableRunArtifact) -> None:
    _atomic_write(path, artifact.to_dict())


def load_run_artifact(path: Path) -> RoundtableRunArtifact:
    data = _load_json(path)
    try:
        return RoundtableRunArtifact(
            session_key=data["session_key"],
            run_id=data["run_id"],
            created_at=data["created_at"],
            markdown_path=data["markdown_path"],
            json_path=data["json_path"],
        )
    except (KeyError, TypeError) as exc:
        raise RoundtableStateCorruptionError(
            f"Invalid run artifact state in file: {path}"
        ) from exc

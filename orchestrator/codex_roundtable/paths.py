import os
from pathlib import Path


def roundtable_home() -> Path:
    override = os.environ.get("CODEX_ROUNDTABLE_HOME")
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / ".codex" / "codex-roundtable"


def sessions_dir() -> Path:
    return roundtable_home() / "sessions"


def runs_dir() -> Path:
    return roundtable_home() / "runs"


def logs_dir() -> Path:
    return roundtable_home() / "logs"


def session_dir(session_key: str) -> Path:
    return sessions_dir() / session_key


def session_state_path(session_key: str) -> Path:
    return session_dir(session_key) / "session.json"


def session_log_path(session_key: str) -> Path:
    return logs_dir() / "sessions" / f"{session_key}.jsonl"


def run_dir(session_key: str) -> Path:
    return runs_dir() / session_key


def run_log_path(session_key: str, run_id: str) -> Path:
    return logs_dir() / "runs" / session_key / f"{run_id}.jsonl"

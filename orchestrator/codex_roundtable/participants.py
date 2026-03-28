"""Thin participant adapters for shelling out to local participant CLIs."""

from collections.abc import Callable
import subprocess
import time

CommandBuilder = Callable[[str, str, str | None], list[str]]


def build_claude_command(prompt: str, workspace_root: str, thread_name: str | None) -> list[str]:
    """Build a CLI command for invoking Claude through an external adapter."""
    command = [
        "codex2claude",
        "--workspace-root",
        workspace_root,
        "--prompt",
        prompt,
    ]
    if thread_name:
        command.extend(["--thread-name", thread_name])
    return command


def build_opencode_command(prompt: str, workspace_root: str, thread_name: str | None) -> list[str]:
    """Build a CLI command for invoking OpenCode through an external adapter."""
    command = [
        "codex2opencode",
        "--workspace-root",
        workspace_root,
        "--prompt",
        prompt,
    ]
    if thread_name:
        command.extend(["--thread-name", thread_name])
    return command


PARTICIPANTS: dict[str, dict[str, object]] = {
    "claude": {
        "command_builder": build_claude_command,
        "supports_threads": True,
    },
    "opencode": {
        "command_builder": build_opencode_command,
        "supports_threads": True,
    },
}


def invoke_participant(
    participant_id: str,
    prompt: str,
    workspace_root: str,
    thread_name: str | None,
    timeout_seconds: int,
) -> dict[str, object]:
    """Invoke a participant adapter command and normalize the result shape."""
    started = time.monotonic()
    metadata = PARTICIPANTS.get(participant_id)
    if metadata is None:
        finished = time.monotonic()
        return {
            "participant_id": participant_id,
            "status": "error",
            "response": None,
            "duration_ms": _duration_ms(started, finished),
            "error_detail": f"Unsupported participant: {participant_id}",
        }

    command_builder = metadata["command_builder"]
    assert callable(command_builder)
    effective_thread_name = thread_name if metadata["supports_threads"] else None
    command = command_builder(prompt, workspace_root, effective_thread_name)

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            check=False,
            text=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        finished = time.monotonic()
        return {
            "participant_id": participant_id,
            "status": "timeout",
            "response": None,
            "duration_ms": _duration_ms(started, finished),
            "error_detail": f"Participant '{participant_id}' timed out after {timeout_seconds}s",
        }
    except FileNotFoundError:
        finished = time.monotonic()
        return {
            "participant_id": participant_id,
            "status": "error",
            "response": None,
            "duration_ms": _duration_ms(started, finished),
            "error_detail": f"Participant executable not found: {command[0]}",
        }
    except OSError as exc:
        finished = time.monotonic()
        return {
            "participant_id": participant_id,
            "status": "error",
            "response": None,
            "duration_ms": _duration_ms(started, finished),
            "error_detail": f"Participant invocation failed: {exc}",
        }

    finished = time.monotonic()
    if completed.returncode != 0:
        detail = completed.stderr.strip()
        if not detail:
            detail = f"Participant exited with code {completed.returncode}"
        return {
            "participant_id": participant_id,
            "status": "error",
            "response": None,
            "duration_ms": _duration_ms(started, finished),
            "error_detail": detail,
        }

    response = completed.stdout.strip()
    if not response:
        return {
            "participant_id": participant_id,
            "status": "error",
            "response": None,
            "duration_ms": _duration_ms(started, finished),
            "error_detail": "Participant returned malformed output (empty stdout)",
        }

    return {
        "participant_id": participant_id,
        "status": "success",
        "response": response,
        "duration_ms": _duration_ms(started, finished),
        "error_detail": None,
    }


def _duration_ms(started: float, finished: float) -> int:
    return max(0, int(round((finished - started) * 1000)))

import os
from pathlib import Path


def roundtable_home() -> Path:
    override = os.environ.get("CODEX_ROUNDTABLE_HOME")
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / ".codex" / "codex-roundtable"

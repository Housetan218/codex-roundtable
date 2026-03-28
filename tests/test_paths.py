import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class PathsTest(unittest.TestCase):
    def test_roundtable_home_defaults_under_home_codex(self) -> None:
        from codex_roundtable.paths import roundtable_home

        with tempfile.TemporaryDirectory() as temp_dir:
            with mock.patch.dict(
                os.environ,
                {"HOME": temp_dir},
                clear=False,
            ):
                self.assertEqual(
                    roundtable_home(),
                    Path(temp_dir) / ".codex" / "codex-roundtable",
                )

    def test_roundtable_home_honors_override_env(self) -> None:
        from codex_roundtable.paths import roundtable_home

        with tempfile.TemporaryDirectory() as temp_dir:
            override = Path(temp_dir) / "state"
            with mock.patch.dict(
                os.environ,
                {"CODEX_ROUNDTABLE_HOME": str(override)},
                clear=False,
            ):
                self.assertEqual(roundtable_home(), override.resolve())

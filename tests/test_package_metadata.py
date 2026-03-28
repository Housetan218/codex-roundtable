import importlib
import os
import pathlib
import subprocess
import sys
import tomllib
import unittest


class PackageMetadataTest(unittest.TestCase):
    def test_project_metadata_and_entrypoint_exist(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[1]
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        project = data["project"]
        script_target = project["scripts"]["codex-roundtable"]

        self.assertEqual(data["project"]["name"], "codex-roundtable")
        self.assertEqual(data["project"]["requires-python"], ">=3.11")
        self.assertEqual(script_target, "codex_roundtable.cli:main")

        self.assertEqual(project["version"], "0.1.0")
        with self.subTest("version matches package version module"):
            sys.path.insert(0, str(root / "orchestrator"))
            try:
                version_module = importlib.import_module("codex_roundtable.version")
                self.assertEqual(project["version"], version_module.__version__)
            finally:
                sys.path.pop(0)

        module_name, function_name = script_target.split(":", maxsplit=1)
        with self.subTest("script target is importable and callable"):
            sys.path.insert(0, str(root / "orchestrator"))
            try:
                module = importlib.import_module(module_name)
                entrypoint = getattr(module, function_name)
                self.assertTrue(callable(entrypoint))
                result = entrypoint([])
            finally:
                sys.path.pop(0)
            self.assertIsInstance(result, int)

    def test_module_entrypoint_smoke(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        existing = env.get("PYTHONPATH")
        env["PYTHONPATH"] = (
            f"orchestrator:{existing}" if existing else "orchestrator"
        )

        result = subprocess.run(
            [sys.executable, "-m", "codex_roundtable"],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=f"stdout={result.stdout!r} stderr={result.stderr!r}",
        )

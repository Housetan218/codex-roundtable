import pathlib
import tomllib
import unittest


class PackageMetadataTest(unittest.TestCase):
    def test_project_metadata_and_entrypoint_exist(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[1]
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "codex-roundtable")
        self.assertEqual(data["project"]["requires-python"], ">=3.11")
        self.assertEqual(
            data["project"]["scripts"]["codex-roundtable"],
            "codex_roundtable.cli:main",
        )

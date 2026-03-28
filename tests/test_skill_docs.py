import pathlib
import unittest


class SkillDocsTest(unittest.TestCase):
    def test_readme_mentions_doctor_and_discuss(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[1]
        readme = (root / "README.md").read_text(encoding="utf-8")
        self.assertIn("codex-roundtable discuss", readme)
        self.assertIn("codex-roundtable doctor", readme)

    def test_skill_doc_is_thin_cli_router(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[1]
        skill_path = root / "skills" / "codex-roundtable" / "SKILL.md"
        self.assertTrue(skill_path.exists(), msg=f"Missing skill doc: {skill_path}")
        skill = skill_path.read_text(encoding="utf-8")
        self.assertIn("codex-roundtable discuss", skill)
        self.assertIn("codex-roundtable status", skill)
        self.assertIn("codex-roundtable doctor", skill)
        self.assertNotIn("build prompts", skill.lower())
        self.assertNotIn("manage session state", skill.lower())

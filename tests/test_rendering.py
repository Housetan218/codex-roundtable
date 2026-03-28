import unittest


class RenderingTest(unittest.TestCase):
    def test_render_artifact_markdown_includes_synthesis_sections(self) -> None:
        from codex_roundtable.rendering import render_artifact_markdown

        artifact = {
            "topic": "Should we split the API package?",
            "status": "ok",
            "participants": ["claude", "opencode"],
            "rounds": [
                {
                    "round_index": 1,
                    "responses": [
                        {
                            "participant_id": "claude",
                            "status": "success",
                            "response": "Prefer additive migration with compatibility shims.",
                        },
                        {
                            "participant_id": "opencode",
                            "status": "success",
                            "response": "Stage rollout and monitor migration blast radius.",
                        },
                    ],
                }
            ],
            "synthesis": {
                "consensus": ["Use staged rollout with explicit checkpoints."],
                "disagreements": ["claude favors longer compatibility windows."],
                "risks": ["Migration timeline could slip without strict ownership."],
                "recommendation": "Proceed with split after adding telemetry gates.",
                "confidence": "medium",
            },
        }

        markdown = render_artifact_markdown(artifact)

        self.assertIn("# Codex Roundtable Artifact", markdown)
        self.assertIn("**Topic:** Should we split the API package?", markdown)
        self.assertIn("- claude", markdown)
        self.assertIn("- opencode", markdown)
        self.assertIn("### claude", markdown)
        self.assertIn("### opencode", markdown)
        self.assertIn("## Consensus", markdown)
        self.assertIn("## Disagreements", markdown)
        self.assertIn("Proceed with split after adding telemetry gates.", markdown)
        self.assertIn("## Confidence", markdown)

    def test_render_artifact_markdown_handles_missing_synthesis_for_failed_artifact(self) -> None:
        from codex_roundtable.rendering import render_artifact_markdown

        artifact = {
            "topic": "Should we split the API package?",
            "status": "failed",
            "participants": ["claude", "opencode"],
            "rounds": [
                {
                    "round_index": 1,
                    "responses": [
                        {
                            "participant_id": "claude",
                            "status": "error",
                            "response": "",
                        },
                        {
                            "participant_id": "opencode",
                            "status": "timeout",
                            "response": "",
                        },
                    ],
                }
            ],
        }

        markdown = render_artifact_markdown(artifact)

        self.assertIn("**Status:** failed", markdown)
        self.assertIn("## Synthesis", markdown)
        self.assertIn("No synthesis was produced", markdown)

    def test_render_artifact_stdout_summary_for_synthesized_artifact(self) -> None:
        from codex_roundtable.rendering import render_artifact_stdout_summary

        artifact = {
            "topic": "Should we split the API package?",
            "status": "degraded",
            "participants": ["claude", "opencode"],
            "rounds": [
                {
                    "round_index": 1,
                    "responses": [
                        {"participant_id": "claude", "status": "success", "response": "A"},
                        {"participant_id": "opencode", "status": "error", "response": ""},
                    ],
                }
            ],
            "synthesis": {
                "consensus": [],
                "disagreements": [],
                "risks": [],
                "recommendation": "Proceed with guardrails.",
                "confidence": "low",
            },
        }

        summary = render_artifact_stdout_summary(artifact)

        self.assertIn("topic=Should we split the API package?", summary)
        self.assertIn("status=degraded", summary)
        self.assertIn("success=1", summary)
        self.assertIn("error=1", summary)
        self.assertIn("recommendation=Proceed with guardrails.", summary)

    def test_render_artifact_stdout_summary_for_failed_artifact(self) -> None:
        from codex_roundtable.rendering import render_artifact_stdout_summary

        artifact = {
            "topic": "Should we split the API package?",
            "status": "failed",
            "participants": ["claude", "opencode"],
            "rounds": [
                {
                    "round_index": 1,
                    "responses": [
                        {"participant_id": "claude", "status": "error", "response": ""},
                        {"participant_id": "opencode", "status": "timeout", "response": ""},
                    ],
                }
            ],
        }

        summary = render_artifact_stdout_summary(artifact)

        self.assertIn("topic=Should we split the API package?", summary)
        self.assertIn("status=failed", summary)
        self.assertIn("No participant succeeded", summary)

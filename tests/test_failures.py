import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class FailuresTest(unittest.TestCase):
    def test_run_discussion_all_participants_fail_writes_failed_artifact_and_raises(self) -> None:
        from codex_roundtable.errors import (
            EXIT_ALL_PARTICIPANTS_FAILED,
            RoundtableAllParticipantsFailedError,
            exit_code_for_error,
        )
        from codex_roundtable.orchestrator import run_discussion

        with tempfile.TemporaryDirectory() as temp_dir:
            state_root = Path(temp_dir) / "state"
            with mock.patch.dict(
                os.environ,
                {"CODEX_ROUNDTABLE_HOME": str(state_root)},
                clear=False,
            ):
                with mock.patch(
                    "codex_roundtable.participants.invoke_participant",
                    side_effect=[
                        {
                            "participant_id": "claude",
                            "status": "error",
                            "response": None,
                            "duration_ms": 9,
                            "error_detail": "claude failed",
                        },
                        {
                            "participant_id": "opencode",
                            "status": "timeout",
                            "response": None,
                            "duration_ms": 10,
                            "error_detail": "opencode timed out",
                        },
                    ],
                ):
                    with self.assertRaises(RoundtableAllParticipantsFailedError) as raised:
                        run_discussion(
                            topic="topic",
                            workspace=temp_dir,
                            session_name="all-failed-session",
                        )

                self.assertEqual(exit_code_for_error(raised.exception), EXIT_ALL_PARTICIPANTS_FAILED)

                json_artifacts = sorted((state_root / "runs").glob("*/*.json"))
                markdown_artifacts = sorted((state_root / "runs").glob("*/*.md"))
                self.assertEqual(len(json_artifacts), 1)
                self.assertEqual(len(markdown_artifacts), 1)

                payload = json.loads(json_artifacts[0].read_text(encoding="utf-8"))
                self.assertEqual(payload["version"], "1.0")
                self.assertEqual(payload["moderator"], "codex")
                self.assertIn("started_at", payload)
                self.assertIn("ended_at", payload)
                self.assertTrue(payload["metadata"]["degraded"])
                self.assertEqual(payload["status"], "failed")
                self.assertNotIn("synthesis", payload)
                self.assertEqual(payload["participants"], ["claude", "opencode"])
                self.assertEqual(payload["rounds"][0]["round_index"], 1)
                self.assertEqual(len(payload["rounds"][0]["responses"]), 2)

    def test_run_discussion_normalizes_malformed_success_payload_to_error(self) -> None:
        from codex_roundtable.orchestrator import run_discussion

        with tempfile.TemporaryDirectory() as temp_dir:
            state_root = Path(temp_dir) / "state"
            with mock.patch.dict(
                os.environ,
                {"CODEX_ROUNDTABLE_HOME": str(state_root)},
                clear=False,
            ):
                with mock.patch(
                    "codex_roundtable.participants.invoke_participant",
                    side_effect=[
                        {
                            "participant_id": "claude",
                            "status": "success",
                            "response": None,
                            "duration_ms": "9",
                            "error_detail": {"detail": "bad-shape"},
                        },
                        {
                            "participant_id": "opencode",
                            "status": "success",
                            "response": "usable response",
                            "duration_ms": 10,
                            "error_detail": None,
                        },
                    ],
                ):
                    artifact = run_discussion(
                        topic="topic",
                        workspace=temp_dir,
                        session_name="malformed-success",
                    )

        responses = {item["participant_id"]: item for item in artifact["rounds"][0]["responses"]}
        self.assertEqual(artifact["status"], "degraded")
        self.assertEqual(responses["claude"]["status"], "error")
        self.assertIsNone(responses["claude"]["response"])
        self.assertIn("malformed success payload", responses["claude"]["error_detail"])
        self.assertEqual(responses["opencode"]["status"], "success")

    def test_run_discussion_invalid_requested_participant_raises_invalid_arguments(self) -> None:
        from codex_roundtable.errors import RoundtableInvalidArgumentsError
        from codex_roundtable.orchestrator import run_discussion

        with tempfile.TemporaryDirectory() as temp_dir:
            state_root = Path(temp_dir) / "state"
            with mock.patch.dict(
                os.environ,
                {"CODEX_ROUNDTABLE_HOME": str(state_root)},
                clear=False,
            ):
                with self.assertRaises(RoundtableInvalidArgumentsError):
                    run_discussion(
                        topic="topic",
                        workspace=temp_dir,
                        session_name="invalid",
                        participants=["claude", "unknown"],
                    )

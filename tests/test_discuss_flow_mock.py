import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class DiscussFlowMockTest(unittest.TestCase):
    def test_run_discussion_all_success_status_ok_and_artifacts_written(self) -> None:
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
                            "response": "Claude response",
                            "duration_ms": 10,
                            "error_detail": None,
                        },
                        {
                            "participant_id": "opencode",
                            "status": "success",
                            "response": "OpenCode response",
                            "duration_ms": 11,
                            "error_detail": None,
                        },
                    ],
                ):
                    artifact = run_discussion(
                        topic="Should we split repos?",
                        workspace=temp_dir,
                        session_name="design",
                    )

                self.assertEqual(artifact["status"], "ok")
                self.assertEqual(artifact["version"], "1.0")
                self.assertEqual(artifact["moderator"], "codex")
                self.assertIn("started_at", artifact)
                self.assertIn("ended_at", artifact)
                self.assertIn("metadata", artifact)
                self.assertFalse(artifact["metadata"]["degraded"])
                self.assertEqual(artifact["participants"], ["claude", "opencode"])
                self.assertIn("synthesis", artifact)
                self.assertIn("rounds", artifact)
                self.assertEqual(len(artifact["rounds"]), 1)
                self.assertEqual(artifact["rounds"][0]["round_index"], 1)
                self.assertEqual(len(artifact["rounds"][0]["responses"]), 2)

                json_path = Path(str(artifact["json_path"]))
                markdown_path = Path(str(artifact["markdown_path"]))
                self.assertTrue(json_path.exists())
                self.assertTrue(markdown_path.exists())

                persisted = json.loads(json_path.read_text(encoding="utf-8"))
                self.assertEqual(persisted["version"], "1.0")
                self.assertEqual(persisted["moderator"], "codex")
                self.assertIn("started_at", persisted)
                self.assertIn("ended_at", persisted)
                self.assertFalse(persisted["metadata"]["degraded"])
                self.assertEqual(persisted["status"], "ok")
                self.assertIn("synthesis", persisted)

    def test_run_discussion_partial_failure_status_degraded_with_synthesis(self) -> None:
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
                            "response": "Claude response",
                            "duration_ms": 10,
                            "error_detail": None,
                        },
                        {
                            "participant_id": "opencode",
                            "status": "error",
                            "response": None,
                            "duration_ms": 15,
                            "error_detail": "adapter failed",
                        },
                    ],
                ):
                    artifact = run_discussion(
                        topic="Should we split repos?",
                        workspace=temp_dir,
                        session_name="design",
                    )

        self.assertEqual(artifact["status"], "degraded")
        self.assertTrue(artifact["metadata"]["degraded"])
        self.assertIn("synthesis", artifact)
        self.assertEqual(artifact["participants"], ["claude", "opencode"])
        responses = artifact["rounds"][0]["responses"]
        statuses = sorted(str(item["status"]) for item in responses)
        self.assertEqual(statuses, ["error", "success"])

    def test_run_discussion_reuses_thread_names_and_increments_binding_counters(self) -> None:
        from codex_roundtable.orchestrator import run_discussion
        from codex_roundtable.paths import session_state_path
        from codex_roundtable.session_store import load_session

        invocations: list[tuple[str, str | None]] = []

        def invoke_stub(
            participant_id: str,
            prompt: str,
            workspace_root: str,
            thread_name: str | None,
            timeout_seconds: int,
        ) -> dict[str, object]:
            _ = prompt, workspace_root, timeout_seconds
            invocations.append((participant_id, thread_name))
            return {
                "participant_id": participant_id,
                "status": "success",
                "response": f"{participant_id} response",
                "duration_ms": 5,
                "error_detail": None,
            }

        with tempfile.TemporaryDirectory() as temp_dir:
            state_root = Path(temp_dir) / "state"
            with mock.patch.dict(
                os.environ,
                {"CODEX_ROUNDTABLE_HOME": str(state_root)},
                clear=False,
            ):
                with mock.patch(
                    "codex_roundtable.participants.invoke_participant",
                    side_effect=invoke_stub,
                ):
                    first = run_discussion(
                        topic="topic-1",
                        workspace=temp_dir,
                        session_name="stable-session",
                    )
                    second = run_discussion(
                        topic="topic-2",
                        workspace=temp_dir,
                        session_name="stable-session",
                    )

                session = load_session(session_state_path(str(first["session_key"])))

        self.assertEqual(first["session_key"], second["session_key"])
        self.assertEqual(len(invocations), 4)
        first_run = invocations[:2]
        second_run = invocations[2:]

        first_threads = {participant_id: thread for participant_id, thread in first_run}
        second_threads = {participant_id: thread for participant_id, thread in second_run}
        self.assertEqual(set(first_threads.keys()), {"claude", "opencode"})
        self.assertEqual(first_threads, second_threads)
        self.assertTrue(all(thread for thread in first_threads.values()))

        bindings_by_participant = {
            binding.participant_id: binding for binding in session.participant_bindings
        }
        self.assertEqual(set(bindings_by_participant.keys()), {"claude", "opencode"})
        self.assertEqual(bindings_by_participant["claude"].thread_name, first_threads["claude"])
        self.assertEqual(bindings_by_participant["opencode"].thread_name, first_threads["opencode"])
        self.assertEqual(bindings_by_participant["claude"].run_count, 2)
        self.assertEqual(bindings_by_participant["opencode"].run_count, 2)

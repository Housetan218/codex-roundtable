import subprocess
import unittest
from unittest import mock


class ParticipantAdaptersTest(unittest.TestCase):
    def test_invoke_participant_success(self) -> None:
        from codex_roundtable.participants import invoke_participant

        completed = subprocess.CompletedProcess(
            args=["claude", "reply"],
            returncode=0,
            stdout="hello from claude\n",
            stderr="",
        )
        with (
            mock.patch("codex_roundtable.participants.time.monotonic", side_effect=[10.0, 10.2]),
            mock.patch("codex_roundtable.participants.subprocess.run", return_value=completed),
        ):
            result = invoke_participant(
                participant_id="claude",
                prompt="hi",
                workspace_root="/tmp/workspace",
                thread_name="thread-1",
                timeout_seconds=30,
            )

        self.assertEqual(result["participant_id"], "claude")
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["response"], "hello from claude")
        self.assertEqual(result["duration_ms"], 200)
        self.assertIsNone(result["error_detail"])

    def test_invoke_participant_timeout(self) -> None:
        from codex_roundtable.participants import invoke_participant

        timeout_error = subprocess.TimeoutExpired(cmd=["claude"], timeout=1)
        with (
            mock.patch("codex_roundtable.participants.time.monotonic", side_effect=[20.0, 20.5]),
            mock.patch("codex_roundtable.participants.subprocess.run", side_effect=timeout_error),
        ):
            result = invoke_participant(
                participant_id="claude",
                prompt="hi",
                workspace_root="/tmp/workspace",
                thread_name="thread-1",
                timeout_seconds=1,
            )

        self.assertEqual(result["participant_id"], "claude")
        self.assertEqual(result["status"], "timeout")
        self.assertIsNone(result["response"])
        self.assertEqual(result["duration_ms"], 500)
        self.assertIn("timed out", str(result["error_detail"]))

    def test_invoke_participant_missing_binary(self) -> None:
        from codex_roundtable.participants import invoke_participant

        with (
            mock.patch("codex_roundtable.participants.time.monotonic", side_effect=[30.0, 30.1]),
            mock.patch(
                "codex_roundtable.participants.subprocess.run",
                side_effect=FileNotFoundError("No such file or directory: 'opencode'"),
            ),
        ):
            result = invoke_participant(
                participant_id="opencode",
                prompt="hi",
                workspace_root="/tmp/workspace",
                thread_name="thread-1",
                timeout_seconds=5,
            )

        self.assertEqual(result["participant_id"], "opencode")
        self.assertEqual(result["status"], "error")
        self.assertIsNone(result["response"])
        self.assertEqual(result["duration_ms"], 100)
        self.assertIn("not found", str(result["error_detail"]))
        self.assertIn("opencode", str(result["error_detail"]))

    def test_invoke_participant_malformed_output(self) -> None:
        from codex_roundtable.participants import invoke_participant

        completed = subprocess.CompletedProcess(
            args=["opencode", "reply"],
            returncode=0,
            stdout="   \n",
            stderr="",
        )
        with (
            mock.patch("codex_roundtable.participants.time.monotonic", side_effect=[40.0, 40.05]),
            mock.patch("codex_roundtable.participants.subprocess.run", return_value=completed),
        ):
            result = invoke_participant(
                participant_id="opencode",
                prompt="hi",
                workspace_root="/tmp/workspace",
                thread_name="thread-1",
                timeout_seconds=5,
            )

        self.assertEqual(result["participant_id"], "opencode")
        self.assertEqual(result["status"], "error")
        self.assertIsNone(result["response"])
        self.assertEqual(result["duration_ms"], 50)
        self.assertIn("malformed", str(result["error_detail"]))


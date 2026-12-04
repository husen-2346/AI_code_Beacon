"""Unit tests for antigravity-plugin/scripts/beacon_hook.py."""

import io
import json
import logging
import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

PLUGIN_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PLUGIN_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import beacon_hook  # noqa: E402


class TestBeaconHook(unittest.TestCase):
    def test_valid_event_parsing(self) -> None:
        raw = json.dumps({"hookEventName": "SessionStart", "conversationId": "abc"})
        parsed = beacon_hook.parse_hook_payload(raw)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["hookEventName"], "SessionStart")

    def test_invalid_json_handling(self) -> None:
        for bad in ("", "   ", "{not-json", "[1, 2, 3]"):
            self.assertIsNone(beacon_hook.parse_hook_payload(bad))

    def test_missing_event_fields(self) -> None:
        self.assertIsNone(beacon_hook.map_event_to_state({}))
        self.assertIsNone(beacon_hook.map_event_to_state({"conversationId": "123"}))
        self.assertIsNone(beacon_hook.map_event_to_state({"hookEventName": 42}))

    def test_unknown_event_handling(self) -> None:
        self.assertIsNone(beacon_hook.map_event_to_state({"hookEventName": "UnknownHook"}))

    def test_verified_event_to_state_mapping(self) -> None:
        self.assertEqual(
            beacon_hook.map_event_to_state({"hookEventName": "SessionStart"}),
            "idle",
        )
        self.assertEqual(
            beacon_hook.map_event_to_state({"hookEventName": "PreInvocation"}),
            "thinking",
        )
        self.assertEqual(
            beacon_hook.map_event_to_state({"hookEventName": "PostToolUse"}),
            "working",
        )
        self.assertEqual(
            beacon_hook.map_event_to_state(
                {"hookEventName": "PostToolUse", "error": "exit status 1"}
            ),
            "error",
        )
        self.assertEqual(
            beacon_hook.map_event_to_state(
                {
                    "hookEventName": "Stop",
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                }
            ),
            "done",
        )
        self.assertEqual(
            beacon_hook.map_event_to_state(
                {"hookEventName": "Stop", "terminationReason": "ERROR"}
            ),
            "error",
        )
        self.assertEqual(
            beacon_hook.map_event_to_state(
                {"hookEventName": "Stop", "terminationReason": "USER_CANCELED"}
            ),
            "idle",
        )

    def test_unsupported_and_ambiguous_stop_events(self) -> None:
        for reason in ("MAX_INVOCATIONS", "TERMINAL_STEP_TYPE", "INJECTED_RESPONSE", None):
            self.assertIsNone(
                beacon_hook.map_event_to_state(
                    {"hookEventName": "Stop", "terminationReason": reason}
                )
            )
        self.assertIsNone(
            beacon_hook.map_event_to_state(
                {
                    "hookEventName": "Stop",
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": False,
                }
            )
        )

    def test_udp_message_formatting_with_mock_socket(self) -> None:
        mock_sock = MagicMock()
        with patch("beacon_hook.socket.socket", return_value=mock_sock):
            ok = beacon_hook.send_udp_state("thinking")
        self.assertTrue(ok)
        mock_sock.settimeout.assert_called_once_with(beacon_hook.UDP_TIMEOUT_SECONDS)
        mock_sock.sendto.assert_called_once_with(b"thinking", ("127.0.0.1", 5055))
        mock_sock.close.assert_called_once()

    def test_udp_receiver_unavailable_does_not_crash(self) -> None:
        with patch("beacon_hook.socket.socket") as sock_cls:
            sock_instance = MagicMock()
            sock_instance.sendto.side_effect = OSError("Connection refused")
            sock_cls.return_value = sock_instance

            stdin = io.StringIO(json.dumps({"hookEventName": "SessionStart"}))
            stdout = io.StringIO()
            exit_code = beacon_hook.process_stdin(stdin, stdout)

        self.assertEqual(exit_code, 0)
        self.assertEqual(stdout.getvalue().strip(), "{}")

    def test_invalid_state_and_non_loopback_rejected(self) -> None:
        self.assertFalse(beacon_hook.send_udp_state("invalid_state"))
        self.assertFalse(beacon_hook.send_udp_state("idle", host="0.0.0.0"))
        self.assertFalse(beacon_hook.send_udp_state("idle", host="192.168.1.10"))

    def test_sensitive_data_redacted_in_logs(self) -> None:
        secret_prompt = "SECRET_PROMPT_DO_NOT_LOG"
        secret_arg = "API_KEY=super_secret_token"
        secret_path = "C:\\Users\\secret\\repo\\file.py"
        payload = {
            "hookEventName": "PostToolUse",
            "lastUserInput": secret_prompt,
            "transcriptPath": secret_path,
            "toolCall": {"name": "run_command", "args": {"CommandLine": secret_arg}},
            "error": "sensitive stderr token",
        }

        summary = beacon_hook.sanitize_event_summary(payload)
        self.assertEqual(
            summary,
            {"hookEventName": "PostToolUse", "terminationReason": None, "hasError": True},
        )

        with self.assertLogs("ai_agent_beacon.hook", level=logging.DEBUG) as logs:
            with patch("beacon_hook.send_udp_state", return_value=True):
                beacon_hook.process_stdin(io.StringIO(json.dumps(payload)), io.StringIO())

        joined_logs = "\n".join(logs.output)
        self.assertNotIn(secret_prompt, joined_logs)
        self.assertNotIn(secret_arg, joined_logs)
        self.assertNotIn(secret_path, joined_logs)
        self.assertNotIn("sensitive stderr token", joined_logs)

    def test_windows_command_execution_and_loopback_udp(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("127.0.0.1", 0))
        sock.settimeout(1.0)
        _, bound_port = sock.getsockname()

        try:
            # Verify real loopback datagram delivery to a local UDP socket.
            self.assertTrue(beacon_hook.send_udp_state("working", port=bound_port))
            data, _ = sock.recvfrom(1024)
            self.assertEqual(data, b"working")
        finally:
            sock.close()

        # Verify subprocess invocation using Windows relative path from plugin dir.
        proc = subprocess.run(
            [sys.executable, "-B", os.path.join("scripts", "beacon_hook.py")],
            cwd=str(PLUGIN_DIR),
            input=json.dumps({"hookEventName": "SessionStart"}),
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "{}")


if __name__ == "__main__":
    unittest.main()

"""Unit tests for desktop/beacon_service.py state parsing and firmware mapping."""

import unittest
from unittest.mock import MagicMock

import beacon_service


class TestBeaconServiceProtocol(unittest.TestCase):
    def test_valid_udp_states(self) -> None:
        for state in ("idle", "thinking", "working", "permission", "error", "done", "offline"):
            self.assertEqual(beacon_service.parse_udp_state(state), state)
            self.assertEqual(beacon_service.parse_udp_state(f"  STATE {state.upper()} \n"), state)

    def test_invalid_udp_states_rejected(self) -> None:
        for invalid in ("", "unknown", "state ", "ping", "started"):
            self.assertIsNone(beacon_service.parse_udp_state(invalid))

    def test_thinking_maps_to_working_for_firmware(self) -> None:
        self.assertEqual(beacon_service.map_state_for_firmware("thinking"), "working")
        for state in ("idle", "working", "permission", "error", "done", "offline"):
            self.assertEqual(beacon_service.map_state_for_firmware(state), state)

    def test_send_state_writes_mapped_ascii_command(self) -> None:
        mock_conn = MagicMock()
        beacon_service.send_state(mock_conn, "thinking")
        mock_conn.write.assert_called_once_with(b"STATE working\n")
        mock_conn.flush.assert_called_once()

        mock_conn.reset_mock()
        beacon_service.send_state(mock_conn, "permission")
        mock_conn.write.assert_called_once_with(b"STATE permission\n")
        mock_conn.flush.assert_called_once()


if __name__ == "__main__":
    unittest.main()

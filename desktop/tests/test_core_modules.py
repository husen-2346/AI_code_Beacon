"""Automated tests for desktop/core modules (config, device, serial, service, plugin)."""

import socket
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import serial

from core.beacon_service import BeaconService
from core.config_manager import AppConfig, load_config, save_config
from core.device_detector import detect_esp32
from core.plugin_manager import get_plugin_status, install_plugin, uninstall_plugin
from core.serial_manager import SerialManager
from core.state_manager import format_ui_state


class TestConfigManager(unittest.TestCase):
    def test_load_save_and_corrupt_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            self.assertEqual(load_config(cfg_path), AppConfig())

            custom = AppConfig(
                auto_detect=False,
                manual_port="COM9",
                start_with_windows=True,
                start_minimized=True,
                setup_completed=True,
                antigravity_enabled=False,
            )
            self.assertTrue(save_config(custom, cfg_path))
            self.assertEqual(load_config(cfg_path), custom)

            cfg_path.write_text("{bad json", encoding="utf-8")
            self.assertEqual(load_config(cfg_path), AppConfig())


class TestDeviceDetector(unittest.TestCase):
    def test_cp210x_auto_and_manual_selection(self) -> None:
        fake_ports = [
            SimpleNamespace(device="COM3", description="Other USB", vid=0x1234, pid=0x5678),
            SimpleNamespace(device="COM7", description="CP210x Bridge", vid=0x10C4, pid=0xEA60),
        ]
        with patch("core.device_detector.list_ports.comports", return_value=fake_ports):
            self.assertEqual(detect_esp32(auto_detect=True), "COM7")
            self.assertEqual(detect_esp32(preferred_port="COM3", auto_detect=False), "COM3")
            self.assertIsNone(detect_esp32(preferred_port="COM99", auto_detect=False))


class TestSerialAndServiceLifecycle(unittest.TestCase):
    def test_serial_connection_failure_and_disconnect(self) -> None:
        mgr = SerialManager(startup_delay=0.0)
        with patch("core.serial_manager.serial.Serial", side_effect=serial.SerialException("Busy")):
            ok, err = mgr.connect("COM7")
        self.assertFalse(ok)
        self.assertIn("Busy", err or "")
        self.assertFalse(mgr.is_connected())

    def test_usb_disconnect_reconnect_and_state_restoration(self) -> None:
        mgr = SerialManager(startup_delay=0.0)
        mock_serial = MagicMock()
        mock_serial.is_open = True

        with patch("core.serial_manager.serial.Serial", return_value=mock_serial):
            ok, _ = mgr.connect("COM7")
        self.assertTrue(ok)
        self.assertEqual(mgr.connected_port(), "COM7")

        # Simulate write failure triggering clean disconnect
        mock_serial.write.side_effect = OSError("Device unplugged")
        ok, _ = mgr.send_state("working")
        self.assertFalse(ok)
        self.assertFalse(mgr.is_connected())

        # Reconnect and restore state
        mock_serial_2 = MagicMock()
        mock_serial_2.is_open = True
        with patch("core.serial_manager.serial.Serial", return_value=mock_serial_2):
            ok, _ = mgr.connect("COM8")
            self.assertTrue(ok)
            ok_send, _ = mgr.send_state("thinking")
            self.assertTrue(ok_send)
        mock_serial_2.write.assert_called_once_with(b"STATE working\n")

    def test_backend_startup_udp_and_shutdown(self) -> None:
        # Find a free ephemeral UDP port
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.bind(("127.0.0.1", 0))
        _, port = probe.getsockname()
        probe.close()

        fake_serial = MagicMock()
        fake_serial.is_connected.return_value = False
        fake_serial.connected_port.return_value = None

        service = BeaconService(udp_port=port, serial_manager=fake_serial)
        with patch("core.beacon_service.detect_esp32", return_value=None):
            ok, err = service.start()
            self.assertTrue(ok, err)

            sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sender.sendto(b"done", ("127.0.0.1", port))
            sender.close()

            deadline = time.monotonic() + 1.5
            while time.monotonic() < deadline:
                if service.get_snapshot().agent_state == "done":
                    break
                time.sleep(0.05)

            snap = service.get_snapshot()
            self.assertTrue(snap.service_running)
            self.assertEqual(snap.agent_state, "done")
            service.stop()
            self.assertFalse(service.get_snapshot().service_running)


class TestPluginManager(unittest.TestCase):
    def test_status_install_backup_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            (fake_home / ".gemini" / "config").mkdir(parents=True)

            status_before = get_plugin_status(home_dir=fake_home)
            self.assertTrue(status_before.antigravity_detected)
            self.assertFalse(status_before.installed)

            ok, _ = install_plugin(home_dir=fake_home)
            self.assertTrue(ok)
            status_after = get_plugin_status(home_dir=fake_home)
            self.assertTrue(status_after.installed)
            self.assertTrue(status_after.valid)

            # Re-install should create a backup in .backups/
            ok2, _ = install_plugin(home_dir=fake_home)
            self.assertTrue(ok2)
            backups_dir = fake_home / ".gemini" / "config" / "plugins" / ".backups"
            self.assertTrue(backups_dir.is_dir())
            self.assertGreaterEqual(len(list(backups_dir.iterdir())), 1)

            # Uninstall should back up and remove
            ok3, _ = uninstall_plugin(home_dir=fake_home)
            self.assertTrue(ok3)
            self.assertFalse(get_plugin_status(home_dir=fake_home).installed)

    def test_ui_state_labels(self) -> None:
        self.assertEqual(format_ui_state(None), "Unknown")
        self.assertEqual(format_ui_state("idle"), "Waiting for Antigravity")
        self.assertEqual(format_ui_state("thinking"), "Agent Working")
        self.assertEqual(format_ui_state("done"), "Task Completed")


if __name__ == "__main__":
    unittest.main()

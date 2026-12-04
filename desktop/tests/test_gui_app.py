"""Headless PySide6 GUI & controller lifecycle tests for AI Agent Beacon."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.main import BeaconAppController  # noqa: E402
from core.beacon_service import ServiceSnapshot  # noqa: E402
from core.config_manager import AppConfig, save_config  # noqa: E402
from core.plugin_manager import PluginStatus  # noqa: E402


class TestDesktopAppController(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._app = QApplication.instance() or QApplication([])

    def test_startup_gui_backend_comm_and_shutdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            save_config(AppConfig(setup_completed=True, start_minimized=True), cfg_path)

            mock_service = MagicMock()
            mock_service.start.return_value = (True, None)
            mock_service.send_test_state.return_value = (True, "Test command written to COM7.")
            mock_service.get_snapshot.return_value = ServiceSnapshot(
                service_running=True,
                device_connected=True,
                com_port="COM7",
                reconnecting=False,
                agent_state=None,
                last_event_time=None,
                error_message=None,
            )

            plugin_status = PluginStatus(
                antigravity_detected=True,
                installed=True,
                valid=True,
                install_path=Path(tmp),
                message="Installed",
            )

            with patch("app.main.get_plugin_status", return_value=plugin_status):
                controller = BeaconAppController(
                    self._app, config_path=cfg_path, service=mock_service
                )
                controller.start(minimized=True)

                # Unknown state when no agent event has been received
                self.assertEqual(controller._main_window.agent_state_value.text(), "Unknown")
                self.assertEqual(controller._main_window.device_status_value.text(), "Beacon Connected")

                # Test Beacon button delegates to backend service
                controller.test_beacon()
                mock_service.send_test_state.assert_called_once_with("working")
                self.assertIn("COM7", controller._main_window.feedback_label.text())

                # Closing main window hides to tray rather than quitting
                controller.show_dashboard()
                self.assertTrue(controller._main_window.isVisible())
                controller._main_window.close()
                self.assertFalse(controller._main_window.isVisible())

                # Graceful shutdown stops backend service
                controller.shutdown()
                mock_service.stop.assert_called_once()


if __name__ == "__main__":
    unittest.main()

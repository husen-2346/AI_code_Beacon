"""Application entry point and lifecycle controller for AI Agent Beacon."""

import logging
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

# Ensure `desktop/` is on sys.path when launched directly as a script
DESKTOP_DIR = Path(__file__).resolve().parent.parent
if str(DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(DESKTOP_DIR))

from app.main_window import MainWindow  # noqa: E402
from app.settings_window import SettingsWindow  # noqa: E402
from app.setup_wizard import SetupWizard  # noqa: E402
from app.tray import BeaconTrayIcon  # noqa: E402
from core.beacon_service import BeaconService, ServiceSnapshot  # noqa: E402
from core.config_manager import (  # noqa: E402
    AppConfig,
    load_config,
    save_config,
    set_windows_autostart,
)
from core.logging_manager import setup_logging  # noqa: E402
from core.plugin_manager import get_plugin_status  # noqa: E402

logger = logging.getLogger("ai_beacon.app")
SINGLE_INSTANCE_SERVER = "AIAgentBeaconSingleInstance"


class ServiceBridge(QObject):
    """Thread-safe signal bridge from background BeaconService to the Qt GUI thread."""

    snapshot_received = Signal(object)


class BeaconAppController(QObject):
    """Coordinates system tray, windows, configuration, and backend lifecycle."""

    def __init__(
        self,
        app: QApplication,
        config_path: Optional[Path] = None,
        service: Optional[BeaconService] = None,
    ) -> None:
        super().__init__(app)
        self._app = app
        self._config_path = config_path
        self._config: AppConfig = load_config(self._config_path)

        self._bridge = ServiceBridge(self)
        self._bridge.snapshot_received.connect(self._on_snapshot)

        self._service = (
            service
            if service is not None
            else BeaconService(on_snapshot=self._emit_snapshot_threadsafe)
        )
        self._service.configure(
            auto_detect=self._config.auto_detect,
            preferred_port=self._config.manual_port,
            antigravity_enabled=self._config.antigravity_enabled,
        )

        self._main_window = MainWindow()
        self._tray = BeaconTrayIcon(self)
        self._settings_dialog: Optional[SettingsWindow] = None
        self._wizard: Optional[SetupWizard] = None

        self._wire_signals()

        # Periodically refresh plugin status without blocking the GUI thread
        self._status_timer = QTimer(self)
        self._status_timer.setInterval(5000)
        self._status_timer.timeout.connect(self._refresh_ui)

    def _emit_snapshot_threadsafe(self, snapshot: ServiceSnapshot) -> None:
        self._bridge.snapshot_received.emit(snapshot)

    def _wire_signals(self) -> None:
        self._main_window.test_beacon_requested.connect(self.test_beacon)
        self._main_window.restart_service_requested.connect(self.restart_service)
        self._main_window.open_settings_requested.connect(self.open_settings)
        self._main_window.rerun_setup_requested.connect(self.open_setup_wizard)

        self._tray.open_requested.connect(self.show_dashboard)
        self._tray.settings_requested.connect(self.open_settings)
        self._tray.test_beacon_requested.connect(self.test_beacon)
        self._tray.restart_service_requested.connect(self.restart_service)
        self._tray.exit_requested.connect(self.shutdown)

    def start(self, minimized: bool = False) -> None:
        """Start backend service, show tray icon, and open dashboard or wizard."""
        ok, err = self._service.start()
        if not ok and err:
            self._main_window.show_feedback(err, is_error=True)

        self._tray.show()
        self._refresh_ui()
        self._status_timer.start()

        if not (minimized or self._config.start_minimized):
            self.show_dashboard()

        if not self._config.setup_completed:
            self.open_setup_wizard()

    def show_dashboard(self) -> None:
        """Show and raise the main dashboard window."""
        self._refresh_ui()
        self._main_window.show()
        self._main_window.raise_()
        self._main_window.activateWindow()

    def open_settings(self) -> None:
        """Open the Settings dialog."""
        if self._settings_dialog is not None and self._settings_dialog.isVisible():
            self._settings_dialog.raise_()
            self._settings_dialog.activateWindow()
            return

        dialog = SettingsWindow(self._config, self._main_window)
        dialog.settings_saved.connect(self._apply_settings)
        dialog.run_setup_requested.connect(self.open_setup_wizard)
        dialog.integration_changed.connect(self._refresh_ui)
        self._settings_dialog = dialog
        dialog.exec()
        self._settings_dialog = None

    def open_setup_wizard(self) -> None:
        """Open the guided setup wizard."""
        if self._wizard is not None and self._wizard.isVisible():
            self._wizard.raise_()
            self._wizard.activateWindow()
            return

        wizard = SetupWizard(self._config, self._service, self._main_window)
        wizard.hardware_configured.connect(self._on_wizard_hardware_configured)
        wizard.setup_completed.connect(self._on_wizard_completed)
        self._wizard = wizard
        wizard.exec()
        self._wizard = None
        self._refresh_ui()

    def test_beacon(self) -> None:
        """Send a test command through the backend and display the result."""
        ok, msg = self._service.send_test_state("working")
        self._main_window.show_feedback(msg, is_error=not ok)

    def restart_service(self) -> None:
        """Restart the background UDP/serial service."""
        ok, err = self._service.restart()
        if ok:
            self._main_window.show_feedback("Background service restarted.", is_error=False)
        else:
            self._main_window.show_feedback(err or "Failed to restart service.", is_error=True)

    def _on_snapshot(self, snapshot: ServiceSnapshot) -> None:
        plugin_status = get_plugin_status()
        self._main_window.update_snapshot(snapshot, plugin_status)
        self._tray.update_status(snapshot, plugin_status)

    def _refresh_ui(self) -> None:
        self._on_snapshot(self._service.get_snapshot())

    def _on_wizard_hardware_configured(self, auto_detect: bool, manual_port: object) -> None:
        port_str = manual_port if isinstance(manual_port, str) else None
        self._config.auto_detect = auto_detect
        self._config.manual_port = port_str
        save_config(self._config, self._config_path)
        self._service.configure(
            auto_detect=self._config.auto_detect,
            preferred_port=self._config.manual_port,
            antigravity_enabled=self._config.antigravity_enabled,
        )

    def _on_wizard_completed(self) -> None:
        self._config.setup_completed = True
        save_config(self._config, self._config_path)
        self._refresh_ui()

    def _apply_settings(self, updated: AppConfig) -> None:
        if updated.start_with_windows != self._config.start_with_windows:
            ok, msg = set_windows_autostart(updated.start_with_windows)
            if not ok:
                self._main_window.show_feedback(msg, is_error=True)
                updated.start_with_windows = self._config.start_with_windows

        self._config = updated
        save_config(self._config, self._config_path)
        self._service.configure(
            auto_detect=self._config.auto_detect,
            preferred_port=self._config.manual_port,
            antigravity_enabled=self._config.antigravity_enabled,
        )
        self._refresh_ui()

    def shutdown(self) -> None:
        """Stop timers, background service, tray icon, and quit the application."""
        logger.info("Shutting down AI Agent Beacon application.")
        self._status_timer.stop()
        self._service.stop()
        self._tray.hide()
        self._main_window.allow_close()
        self._main_window.close()
        self._app.quit()


def _notify_existing_instance(server_name: str = SINGLE_INSTANCE_SERVER) -> bool:
    """Return True if an existing instance is running and was signaled."""
    socket = QLocalSocket()
    socket.connectToServer(server_name)
    if socket.waitForConnected(200):
        socket.write(b"SHOW")
        socket.waitForBytesWritten(200)
        socket.disconnectFromServer()
        return True
    return False


def main(argv: Optional[list[str]] = None) -> int:
    """Application entry point."""
    args = argv if argv is not None else sys.argv[1:]
    setup_logging()
    logger.info("Starting AI Agent Beacon desktop application.")

    app = QApplication(sys.argv)
    app.setApplicationName("AI Agent Beacon")
    app.setQuitOnLastWindowClosed(False)

    if _notify_existing_instance():
        logger.info("Existing instance detected; raising existing window and exiting.")
        return 0

    QLocalServer.removeServer(SINGLE_INSTANCE_SERVER)
    instance_server = QLocalServer(app)
    instance_server.listen(SINGLE_INSTANCE_SERVER)

    controller = BeaconAppController(app)

    def _on_new_connection() -> None:
        conn = instance_server.nextPendingConnection()
        if conn is not None:
            conn.close()
        controller.show_dashboard()

    instance_server.newConnection.connect(_on_new_connection)
    controller.start(minimized="--minimized" in args)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

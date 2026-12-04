"""Windows system tray integration for AI Agent Beacon."""

from typing import Optional

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from app.resources.icon import create_beacon_icon
from core.beacon_service import ServiceSnapshot
from core.plugin_manager import PluginStatus


class BeaconTrayIcon(QSystemTrayIcon):
    """System tray icon and context menu for background operation."""

    open_requested = Signal()
    settings_requested = Signal()
    test_beacon_requested = Signal()
    restart_service_requested = Signal()
    exit_requested = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(create_beacon_icon(connected=False), parent)
        self.setToolTip("AI Agent Beacon")

        self._menu = QMenu()
        self.open_action = QAction("Open AI Agent Beacon", self._menu)
        self.device_status_action = QAction("Device: Beacon Disconnected", self._menu)
        self.device_status_action.setEnabled(False)
        self.integration_status_action = QAction("Antigravity: Checking...", self._menu)
        self.integration_status_action.setEnabled(False)
        self.settings_action = QAction("Settings", self._menu)
        self.test_action = QAction("Test Beacon", self._menu)
        self.restart_action = QAction("Restart Service", self._menu)
        self.exit_action = QAction("Exit", self._menu)

        self._menu.addAction(self.open_action)
        self._menu.addSeparator()
        self._menu.addAction(self.device_status_action)
        self._menu.addAction(self.integration_status_action)
        self._menu.addSeparator()
        self._menu.addAction(self.settings_action)
        self._menu.addAction(self.test_action)
        self._menu.addAction(self.restart_action)
        self._menu.addSeparator()
        self._menu.addAction(self.exit_action)

        self.setContextMenu(self._menu)

        self.open_action.triggered.connect(self.open_requested.emit)
        self.settings_action.triggered.connect(self.settings_requested.emit)
        self.test_action.triggered.connect(self.test_beacon_requested.emit)
        self.restart_action.triggered.connect(self.restart_service_requested.emit)
        self.exit_action.triggered.connect(self.exit_requested.emit)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.open_requested.emit()

    def update_status(self, snapshot: ServiceSnapshot, plugin_status: PluginStatus) -> None:
        """Update tray icon, tooltip, and status menu items."""
        self.setIcon(create_beacon_icon(connected=snapshot.device_connected))

        if snapshot.device_connected:
            dev_text = f"Beacon Connected ({snapshot.com_port})"
        else:
            dev_text = "Beacon Disconnected"
        self.device_status_action.setText(f"Device: {dev_text}")

        if plugin_status.installed and plugin_status.valid:
            ag_text = "Installed"
        elif plugin_status.installed:
            ag_text = "Incomplete"
        else:
            ag_text = "Missing"
        self.integration_status_action.setText(f"Antigravity: {ag_text}")
        self.setToolTip(f"AI Agent Beacon — {dev_text}")

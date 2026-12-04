"""Main dashboard window for AI Agent Beacon."""

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.resources.icon import create_beacon_icon
from core.beacon_service import ServiceSnapshot
from core.plugin_manager import PluginStatus
from core.state_manager import format_ui_state


class MainWindow(QMainWindow):
    """Minimal dashboard displaying device, Antigravity, and service status."""

    test_beacon_requested = Signal()
    restart_service_requested = Signal()
    open_settings_requested = Signal()
    rerun_setup_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._allow_close = False
        self.setWindowTitle("AI Agent Beacon")
        self.setWindowIcon(create_beacon_icon(connected=False))
        self.setMinimumSize(460, 380)

        central = QWidget(self)
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(14)

        # Header
        header_label = QLabel("AI Agent Beacon")
        header_label.setStyleSheet("font-size: 18px; font-weight: 600;")
        subtitle_label = QLabel("Live hardware status monitor for Google Antigravity")
        subtitle_label.setStyleSheet("color: #6B7280;")
        root_layout.addWidget(header_label)
        root_layout.addWidget(subtitle_label)

        # Device Status Group
        device_group = QGroupBox("Device Status")
        device_grid = QGridLayout(device_group)
        self.device_status_value = QLabel("Beacon Disconnected")
        self.com_port_value = QLabel("None")
        self.usb_status_value = QLabel("Waiting for USB device")
        self.reconnect_status_value = QLabel("Idle")

        device_grid.addWidget(QLabel("Connection:"), 0, 0)
        device_grid.addWidget(self.device_status_value, 0, 1)
        device_grid.addWidget(QLabel("COM Port:"), 1, 0)
        device_grid.addWidget(self.com_port_value, 1, 1)
        device_grid.addWidget(QLabel("USB Status:"), 2, 0)
        device_grid.addWidget(self.usb_status_value, 2, 1)
        device_grid.addWidget(QLabel("Reconnection:"), 3, 0)
        device_grid.addWidget(self.reconnect_status_value, 3, 1)
        root_layout.addWidget(device_group)

        # Agent Status Group
        agent_group = QGroupBox("Agent Status")
        agent_grid = QGridLayout(agent_group)
        self.integration_status_value = QLabel("Checking...")
        self.agent_state_value = QLabel("Unknown")
        self.last_event_value = QLabel("None")
        self.service_health_value = QLabel("Stopped")

        agent_grid.addWidget(QLabel("Antigravity Integration:"), 0, 0)
        agent_grid.addWidget(self.integration_status_value, 0, 1)
        agent_grid.addWidget(QLabel("Agent State:"), 1, 0)
        agent_grid.addWidget(self.agent_state_value, 1, 1)
        agent_grid.addWidget(QLabel("Last Event Time:"), 2, 0)
        agent_grid.addWidget(self.last_event_value, 2, 1)
        agent_grid.addWidget(QLabel("Background Service:"), 3, 0)
        agent_grid.addWidget(self.service_health_value, 3, 1)
        root_layout.addWidget(agent_group)

        # Status feedback banner
        self.feedback_label = QLabel("")
        self.feedback_label.setWordWrap(True)
        self.feedback_label.setFrameShape(QFrame.Shape.NoFrame)
        root_layout.addWidget(self.feedback_label)

        # Controls
        controls_layout = QHBoxLayout()
        self.test_btn = QPushButton("Test Beacon")
        self.restart_btn = QPushButton("Restart Service")
        self.settings_btn = QPushButton("Settings")
        self.setup_btn = QPushButton("Re-run Setup")

        self.test_btn.clicked.connect(self.test_beacon_requested.emit)
        self.restart_btn.clicked.connect(self.restart_service_requested.emit)
        self.settings_btn.clicked.connect(self.open_settings_requested.emit)
        self.setup_btn.clicked.connect(self.rerun_setup_requested.emit)

        controls_layout.addWidget(self.test_btn)
        controls_layout.addWidget(self.restart_btn)
        controls_layout.addWidget(self.settings_btn)
        controls_layout.addWidget(self.setup_btn)
        root_layout.addLayout(controls_layout)

    def allow_close(self) -> None:
        """Allow the window to close permanently during application shutdown."""
        self._allow_close = True

    def closeEvent(self, event: QCloseEvent) -> None:
        """Minimize to system tray instead of exiting when closed by the user."""
        if self._allow_close:
            event.accept()
            return
        event.ignore()
        self.hide()

    def update_snapshot(self, snapshot: ServiceSnapshot, plugin_status: PluginStatus) -> None:
        """Update dashboard labels safely on the Qt main thread."""
        self.setWindowIcon(create_beacon_icon(connected=snapshot.device_connected))

        if snapshot.device_connected:
            self.device_status_value.setText("Beacon Connected")
            self.com_port_value.setText(snapshot.com_port or "Unknown")
            self.usb_status_value.setText("Connected")
        else:
            self.device_status_value.setText("Beacon Disconnected")
            self.com_port_value.setText("None")
            self.usb_status_value.setText("Not connected")

        if snapshot.reconnecting:
            self.reconnect_status_value.setText("Attempting to reconnect...")
        else:
            self.reconnect_status_value.setText("Ready" if snapshot.device_connected else "Idle")

        if plugin_status.installed and plugin_status.valid:
            self.integration_status_value.setText("Installed")
        elif plugin_status.installed:
            self.integration_status_value.setText("Incomplete (Repair needed)")
        else:
            self.integration_status_value.setText("Missing")

        self.agent_state_value.setText(format_ui_state(snapshot.agent_state))
        self.last_event_value.setText(snapshot.last_event_time or "None")

        if snapshot.service_running:
            self.service_health_value.setText("Running (UDP 127.0.0.1:5055)")
        elif snapshot.error_message:
            self.service_health_value.setText(f"Error: {snapshot.error_message}")
        else:
            self.service_health_value.setText("Stopped")

    def show_feedback(self, message: str, is_error: bool = False) -> None:
        """Display an inline status message on the dashboard."""
        color = "#DC2626" if is_error else "#16A34A"
        self.feedback_label.setStyleSheet(f"color: {color};")
        self.feedback_label.setText(message)

"""Settings window for AI Agent Beacon."""

import os
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.config_manager import AppConfig
from core.device_detector import list_serial_devices
from core.logging_manager import get_log_dir
from core.plugin_manager import get_plugin_status, install_plugin, uninstall_plugin


class SettingsWindow(QDialog):
    """User preferences, COM port, startup, and integration management dialog."""

    settings_saved = Signal(object)
    run_setup_requested = Signal()
    integration_changed = Signal()

    def __init__(self, config: AppConfig, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._config = config
        self.setWindowTitle("AI Agent Beacon — Settings")
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Hardware & Connection
        hw_group = QGroupBox("Hardware Connection")
        hw_form = QFormLayout(hw_group)
        self.auto_detect_check = QCheckBox("Automatically detect ESP32 beacon")
        self.auto_detect_check.setChecked(config.auto_detect)
        self.auto_detect_check.toggled.connect(self._on_auto_detect_toggled)

        port_row = QHBoxLayout()
        self.port_combo = QComboBox()
        self.refresh_ports_btn = QPushButton("Refresh")
        self.refresh_ports_btn.clicked.connect(self._populate_ports)
        port_row.addWidget(self.port_combo, 1)
        port_row.addWidget(self.refresh_ports_btn)

        hw_form.addRow(self.auto_detect_check)
        hw_form.addRow("Manual COM Port:", port_row)
        layout.addWidget(hw_group)

        # Startup & Tray
        app_group = QGroupBox("Application Behavior")
        app_layout = QVBoxLayout(app_group)
        self.start_windows_check = QCheckBox("Start AI Agent Beacon when Windows starts")
        self.start_windows_check.setChecked(config.start_with_windows)
        self.start_minimized_check = QCheckBox("Start minimized to system tray")
        self.start_minimized_check.setChecked(config.start_minimized)
        self.antigravity_enabled_check = QCheckBox("Enable Antigravity status updates")
        self.antigravity_enabled_check.setChecked(config.antigravity_enabled)

        app_layout.addWidget(self.start_windows_check)
        app_layout.addWidget(self.start_minimized_check)
        app_layout.addWidget(self.antigravity_enabled_check)
        layout.addWidget(app_group)

        # Integration & Logs
        integ_group = QGroupBox("Antigravity Integration & Logs")
        integ_layout = QVBoxLayout(integ_group)
        self.plugin_status_label = QLabel("")
        self.plugin_status_label.setWordWrap(True)

        integ_btns = QHBoxLayout()
        self.repair_btn = QPushButton("Repair Integration")
        self.uninstall_btn = QPushButton("Uninstall Integration")
        self.wizard_btn = QPushButton("Run Setup Wizard")
        self.repair_btn.clicked.connect(self._on_repair_clicked)
        self.uninstall_btn.clicked.connect(self._on_uninstall_clicked)
        self.wizard_btn.clicked.connect(self._on_wizard_clicked)
        integ_btns.addWidget(self.repair_btn)
        integ_btns.addWidget(self.uninstall_btn)
        integ_btns.addWidget(self.wizard_btn)

        log_dir = get_log_dir()
        log_row = QHBoxLayout()
        self.log_path_label = QLabel(f"Logs: {log_dir}")
        self.log_path_label.setWordWrap(True)
        self.open_logs_btn = QPushButton("Open Log Folder")
        self.open_logs_btn.clicked.connect(lambda: self._open_log_folder(log_dir))
        log_row.addWidget(self.log_path_label, 1)
        log_row.addWidget(self.open_logs_btn)

        integ_layout.addWidget(self.plugin_status_label)
        integ_layout.addLayout(integ_btns)
        integ_layout.addLayout(log_row)
        layout.addWidget(integ_group)

        # Save / Cancel
        action_row = QHBoxLayout()
        action_row.addStretch(1)
        self.cancel_btn = QPushButton("Cancel")
        self.save_btn = QPushButton("Save")
        self.cancel_btn.clicked.connect(self.reject)
        self.save_btn.clicked.connect(self._on_save_clicked)
        action_row.addWidget(self.cancel_btn)
        action_row.addWidget(self.save_btn)
        layout.addLayout(action_row)

        self._populate_ports()
        self._on_auto_detect_toggled(config.auto_detect)
        self._refresh_plugin_status()

    def _on_auto_detect_toggled(self, checked: bool) -> None:
        self.port_combo.setEnabled(not checked)
        self.refresh_ports_btn.setEnabled(not checked)

    def _populate_ports(self) -> None:
        self.port_combo.clear()
        devices = list_serial_devices()
        if not devices:
            self.port_combo.addItem("No COM ports detected", None)
            return

        selected_idx = 0
        for idx, dev in enumerate(devices):
            label = f"{dev.device} — {dev.description}"
            if dev.is_supported_esp32:
                label += " (ESP32)"
            self.port_combo.addItem(label, dev.device)
            if self._config.manual_port and dev.device == self._config.manual_port:
                selected_idx = idx
        self.port_combo.setCurrentIndex(selected_idx)

    def _refresh_plugin_status(self) -> None:
        status = get_plugin_status()
        self.plugin_status_label.setText(status.message)

    def _on_repair_clicked(self) -> None:
        ok, msg = install_plugin()
        self._refresh_plugin_status()
        self.integration_changed.emit()
        QMessageBox.information(self, "Antigravity Integration", msg) if ok else QMessageBox.warning(
            self, "Antigravity Integration", msg
        )

    def _on_uninstall_clicked(self) -> None:
        ok, msg = uninstall_plugin()
        self._refresh_plugin_status()
        self.integration_changed.emit()
        QMessageBox.information(self, "Antigravity Integration", msg) if ok else QMessageBox.warning(
            self, "Antigravity Integration", msg
        )

    def _on_wizard_clicked(self) -> None:
        self.close()
        self.run_setup_requested.emit()

    def _open_log_folder(self, log_dir: Path) -> None:
        log_dir.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32" and hasattr(os, "startfile"):
            os.startfile(str(log_dir))
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(log_dir)))

    def _on_save_clicked(self) -> None:
        updated = AppConfig(
            auto_detect=self.auto_detect_check.isChecked(),
            manual_port=self.port_combo.currentData(),
            start_with_windows=self.start_windows_check.isChecked(),
            start_minimized=self.start_minimized_check.isChecked(),
            setup_completed=self._config.setup_completed,
            antigravity_enabled=self.antigravity_enabled_check.isChecked(),
        )
        self.settings_saved.emit(updated)
        self.accept()

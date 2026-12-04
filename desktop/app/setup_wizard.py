"""Guided 5-step first-time setup wizard for AI Agent Beacon."""

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QWizard,
    QWizardPage,
)

from core.beacon_service import BeaconService
from core.config_manager import AppConfig
from core.device_detector import detect_esp32, list_serial_devices
from core.plugin_manager import get_plugin_status, install_plugin, uninstall_plugin


class WelcomePage(QWizardPage):
    """Step 1: Welcome."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setTitle("Welcome to AI Agent Beacon")
        self.setSubTitle("Your desktop companion for Google Antigravity.")

        layout = QVBoxLayout(self)
        intro = QLabel(
            "AI Agent Beacon displays your coding agent's live activity on your "
            "ESP32 OLED desk display and plays gentle audio alerts when tasks finish "
            "or need attention.\n\n"
            "This setup wizard will:\n"
            "1. Connect to your ESP32 Beacon over USB.\n"
            "2. Send a test command to verify serial communication.\n"
            "3. Install the Google Antigravity integration plugin.\n"
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)


class ConnectHardwarePage(QWizardPage):
    """Step 2: Connect Hardware."""

    selection_changed = Signal(bool, object)

    def __init__(self, config: AppConfig, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._config = config
        self.setTitle("Connect Your Hardware")
        self.setSubTitle("Plug your AI Agent Beacon into a USB port.")

        layout = QVBoxLayout(self)
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)

        self.auto_check = QCheckBox("Automatically detect supported ESP32 device")
        self.auto_check.setChecked(config.auto_detect)
        self.auto_check.toggled.connect(self._on_mode_changed)

        self.port_combo = QComboBox()
        self.port_combo.currentIndexChanged.connect(self._emit_selection)

        self.scan_btn = QPushButton("Scan USB Ports")
        self.scan_btn.clicked.connect(self.refresh_devices)

        layout.addWidget(self.status_label)
        layout.addWidget(self.auto_check)
        layout.addWidget(QLabel("Manual COM port fallback:"))
        layout.addWidget(self.port_combo)
        layout.addWidget(self.scan_btn)

    def initializePage(self) -> None:
        self.refresh_devices()

    def refresh_devices(self) -> None:
        devices = list_serial_devices()
        detected = detect_esp32(
            preferred_port=self._config.manual_port,
            auto_detect=self.auto_check.isChecked(),
        )

        self.port_combo.blockSignals(True)
        self.port_combo.clear()
        if not devices:
            self.port_combo.addItem("No COM ports detected", None)
        else:
            for dev in devices:
                label = f"{dev.device} — {dev.description}"
                if dev.is_supported_esp32:
                    label += " (Supported ESP32)"
                self.port_combo.addItem(label, dev.device)
                if detected and dev.device == detected:
                    self.port_combo.setCurrentIndex(self.port_combo.count() - 1)
        self.port_combo.blockSignals(False)

        if detected:
            self.status_label.setText(f"ESP32 beacon detected on {detected}.")
        elif devices:
            self.status_label.setText(
                "No supported CP210x ESP32 was automatically identified. "
                "You can select a COM port manually below."
            )
        else:
            self.status_label.setText(
                "No USB serial devices detected. Check your USB cable and click Scan USB Ports."
            )
        self._on_mode_changed(self.auto_check.isChecked())

    def _on_mode_changed(self, auto_detect: bool) -> None:
        self.port_combo.setEnabled(not auto_detect)
        self._emit_selection()

    def _emit_selection(self) -> None:
        self.selection_changed.emit(self.auto_check.isChecked(), self.port_combo.currentData())


class TestHardwarePage(QWizardPage):
    """Step 3: Test Hardware."""

    def __init__(self, service: BeaconService, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._service = service
        self.setTitle("Test Hardware Communication")
        self.setSubTitle("Send a test state command to your ESP32 over USB serial.")

        layout = QVBoxLayout(self)
        info = QLabel(
            "Click Test Beacon to send a working state command to the connected device. "
            "This verifies that the serial write succeeded; please check your OLED screen "
            "to confirm the display updates."
        )
        info.setWordWrap(True)

        self.test_btn = QPushButton("Test Beacon")
        self.test_btn.clicked.connect(self._run_test)
        self.result_label = QLabel("Not tested yet.")
        self.result_label.setWordWrap(True)

        layout.addWidget(info)
        layout.addWidget(self.test_btn)
        layout.addWidget(self.result_label)

    def _run_test(self) -> None:
        ok, message = self._service.send_test_state("working")
        color = "#16A34A" if ok else "#DC2626"
        self.result_label.setStyleSheet(f"color: {color};")
        self.result_label.setText(message)


class AntigravityPage(QWizardPage):
    """Step 4: Antigravity Integration."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setTitle("Google Antigravity Integration")
        self.setSubTitle("Install the lifecycle hook plugin for Antigravity.")

        layout = QVBoxLayout(self)
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.guidance_label = QLabel("")
        self.guidance_label.setWordWrap(True)

        self.install_btn = QPushButton("Install / Repair Integration")
        self.uninstall_btn = QPushButton("Uninstall Integration")
        self.install_btn.clicked.connect(self._install)
        self.uninstall_btn.clicked.connect(self._uninstall)

        layout.addWidget(self.status_label)
        layout.addWidget(self.install_btn)
        layout.addWidget(self.uninstall_btn)
        layout.addWidget(self.guidance_label)

    def initializePage(self) -> None:
        self._refresh()

    def _refresh(self) -> None:
        status = get_plugin_status()
        self.status_label.setText(status.message)
        if not status.antigravity_detected:
            self.guidance_label.setText(
                f"Antigravity's config directory was not detected yet. "
                f"Installing will place the plugin at {status.install_path}, "
                "which Antigravity discovers automatically."
            )
        else:
            self.guidance_label.setText(f"Plugin location: {status.install_path}")

    def _install(self) -> None:
        ok, msg = install_plugin()
        self._refresh()
        color = "#16A34A" if ok else "#DC2626"
        self.guidance_label.setStyleSheet(f"color: {color};")
        self.guidance_label.setText(msg)

    def _uninstall(self) -> None:
        ok, msg = uninstall_plugin()
        self._refresh()
        color = "#16A34A" if ok else "#DC2626"
        self.guidance_label.setStyleSheet(f"color: {color};")
        self.guidance_label.setText(msg)


class CompletePage(QWizardPage):
    """Step 5: Complete Setup."""

    def __init__(self, service: BeaconService, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._service = service
        self.setTitle("Setup Summary")
        self.setSubTitle("Review your AI Agent Beacon status.")

        layout = QVBoxLayout(self)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)

    def initializePage(self) -> None:
        snap = self._service.get_snapshot()
        plugin = get_plugin_status()

        hw_text = (
            f"Beacon Connected ({snap.com_port})"
            if snap.device_connected
            else "Beacon Disconnected"
        )
        plugin_text = "Installed" if (plugin.installed and plugin.valid) else "Missing / Incomplete"
        backend_text = "Running (UDP 127.0.0.1:5055)" if snap.service_running else "Stopped"

        self.summary_label.setText(
            f"Hardware Status: {hw_text}\n"
            f"Antigravity Plugin: {plugin_text}\n"
            f"Background Service: {backend_text}\n\n"
            "You can now use Google Antigravity normally. AI Agent Beacon will "
            "continue running in the Windows system tray."
        )


class SetupWizard(QWizard):
    """Guided 5-step setup wizard."""

    hardware_configured = Signal(bool, object)
    setup_completed = Signal()

    def __init__(
        self,
        config: AppConfig,
        service: BeaconService,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("AI Agent Beacon — Setup Wizard")
        self.setWizardStyle(QWizard.WizardStyle.ModernStyle)
        self.setMinimumSize(520, 400)

        self.welcome_page = WelcomePage(self)
        self.connect_page = ConnectHardwarePage(config, self)
        self.test_page = TestHardwarePage(service, self)
        self.antigravity_page = AntigravityPage(self)
        self.complete_page = CompletePage(service, self)

        self.connect_page.selection_changed.connect(self.hardware_configured.emit)

        self.addPage(self.welcome_page)
        self.addPage(self.connect_page)
        self.addPage(self.test_page)
        self.addPage(self.antigravity_page)
        self.addPage(self.complete_page)

        self.finished.connect(self._on_finished)

    def _on_finished(self, result: int) -> None:
        if result == QWizard.DialogCode.Accepted:
            self.setup_completed.emit()

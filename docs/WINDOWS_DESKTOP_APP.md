# AI Agent Beacon — Windows Desktop Application

**GUI Framework:** PySide6  
**Serial Backend:** PySerial (`115200` baud)  
**Local IPC:** UDP `127.0.0.1:5055`

---

## 1. Architecture

The desktop application is separated into a hardware/service backend (`desktop/core/`) and a PySide6 GUI layer (`desktop/app/`):

- **`desktop/core/` (Backend & Hardware Layer)**
  - `beacon_service.py`: Background `BeaconService` thread managing the `127.0.0.1:5055` UDP listener and USB serial lifecycle.
  - `serial_manager.py`: Thread-safe `SerialManager` (`threading.Lock`) owning the single ESP32 COM port.
  - `device_detector.py`: CP210x (`0x10C4:0xEA60`) auto-detection and manual COM port fallback.
  - `state_manager.py`: UDP state parsing, `thinking` → `working` firmware mapping, and UI status labels (`Unknown` when no event has been received).
  - `config_manager.py`: Atomic JSON preferences in `%APPDATA%\AI Agent Beacon\config.json` and HKCU Windows Run startup registration.
  - `plugin_manager.py`: Antigravity plugin detection, installation, repair, and removal in `%USERPROFILE%\.gemini\config\plugins\ai-agent-beacon\` with timestamped backups in `.backups/`.
  - `logging_manager.py`: Rotating file logging in `%LOCALAPPDATA%\AI Agent Beacon\logs\beacon.log`.
- **`desktop/app/` (PySide6 GUI Layer)**
  - `main.py`: `BeaconAppController`, single-instance `QLocalServer` guard, and `ServiceBridge` (`Signal(object)`) for thread-safe background-to-GUI updates.
  - `tray.py`: `BeaconTrayIcon` (`QSystemTrayIcon`) with Open, Device/Integration status items, Settings, Test Beacon, Restart Service, and Exit.
  - `main_window.py`: Minimal dashboard showing Device Status, Agent Status, and action controls; closing minimizes to the system tray.
  - `setup_wizard.py`: 5-step `QWizard` (Welcome → Connect Hardware → Test Hardware → Antigravity Integration → Complete Setup).
  - `settings_window.py`: Settings dialog for auto-detect/manual COM port, Windows startup, minimized launch, Antigravity toggle, log folder access, wizard relaunch, and plugin repair/uninstall.

---

## 2. Application Lifecycle

1. `main()` initializes rotating logging and checks `QLocalServer` (`AIAgentBeaconSingleInstance`); if another instance is already running, it signals it to raise the dashboard and exits.
2. `BeaconAppController` loads `config.json`, configures `BeaconService`, starts the background UDP/serial thread, and shows the system tray icon.
3. If `setup_completed` is `False`, the 5-step `SetupWizard` launches automatically.
4. Closing `MainWindow` hides it to the tray; selecting **Exit** in the tray menu stops the `QTimer`, shuts down `BeaconService` (closing UDP socket and serial port), hides the tray icon, and quits `QApplication`.

---

## 3. Configuration & Logging

- **Configuration Path:** `%APPDATA%\AI Agent Beacon\config.json`
- **Log Path:** `%LOCALAPPDATA%\AI Agent Beacon\logs\beacon.log` (1 MB max, 3 backups)
- **Privacy:** No user prompts, source code, tool arguments, or credentials are logged.

---

## 4. Testing

- `desktop/tests/test_core_modules.py`: Covers config load/save/corrupt fallback, CP210x & manual COM detection, serial failures, USB disconnect/reconnect/state restoration, UDP `BeaconService` lifecycle, and plugin install/backup/uninstall.
- `desktop/tests/test_gui_app.py`: Covers headless PySide6 (`QT_QPA_PLATFORM=offscreen`) controller startup, `Unknown` default state, `Test Beacon` delegation, close-to-tray behavior, and graceful shutdown.

---

## 5. Known Limitations

- Standalone PyInstaller `.exe` packaging and Windows installer are not yet implemented (Phase 5).
- Real Windows tray/USB/Antigravity end-to-end testing requires a physical ESP32 and live Antigravity session.

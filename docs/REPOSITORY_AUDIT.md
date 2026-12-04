# AI Agent Beacon — Repository Audit & Architecture

**Audit Date:** 2026-12-02 (Updated after Phase 1 Stabilization & Cleanup)  
**Repository Root:** `AI-Beacon/`

---

## 1. Repository Inventory

| Path | Status | Description |
| :--- | :--- | :--- |
| `firmware/AI_Agent_Beacon.ino` | Active Canonical Firmware | ESP32 + 128×64 SH1106 I2C OLED (`0x3C`, `SDA=21`, `SCL=22`) + buzzer (`GPIO 25`) firmware with animated expressions, `MM:SS` working timer, and non-blocking buzzer patterns. |
| `desktop/app/` | Active GUI Layer | PySide6 Windows system tray app (`main.py`, `tray.py`, `main_window.py`, `setup_wizard.py`, `settings_window.py`, `resources/icon.py`). |
| `desktop/core/` | Active Backend Core | Modular backend (`beacon_service.py`, `serial_manager.py`, `device_detector.py`, `state_manager.py`, `config_manager.py`, `plugin_manager.py`, `logging_manager.py`). |
| `desktop/beacon_service.py` | Active CLI Service | Standalone CLI UDP-to-serial service (preserved). |
| `desktop/requirements.txt` | Active | Lists `pyserial>=3.5` and `PySide6>=6.6`. |
| `desktop/tests/` | Active (12 unit tests) | Automated tests for backend, core modules, and headless PySide6 GUI controller. |
| `docs/WINDOWS_DESKTOP_APP.md` | Active | Windows desktop application architecture, lifecycle, and testing documentation. |
| `desktop/logs/` | Empty directory | Intended for runtime/connection logs. |
| `docs/SERIAL_PROTOCOL.md` | Active | Serial (`115200` baud) and local UDP protocol specification, including `thinking` → `working` mapping and known limitations. |
| `docs/REPOSITORY_AUDIT.md` | Active | This architecture and status audit. |
| `antigravity-plugin/` | Active Plugin | Antigravity lifecycle hook plugin (`plugin.json`, `hooks.json`, `scripts/beacon_hook.py`, 11 unit tests). |
| `installer/` | Active Packaging | PyInstaller specs (`installer/scripts/AI-Agent-Beacon.spec`, `AntigravityBeaconHelper.spec`), `build.ps1`, and Inno Setup 6 script (`installer/AI-Agent-Beacon.iss`). |
| `docs/WINDOWS_INSTALLATION.md` | Active | Windows installation, uninstallation, and troubleshooting guide. |
| `progress.md` | Active | Phase-by-phase implementation and verification log. |
| `README.md` | Active | Developer documentation and hardware overview. |
| `.gitignore` | Active | Excludes Python cache files, virtual environments, logs, build/dist outputs, and OS/IDE artifacts. |
| `LICENSE` | Active | MIT License. |

---

## 2. Layered Architecture

1. **Plugin / Adapter Layer (`antigravity-plugin/` — Not Yet Implemented)**
   - Will capture verified Antigravity lifecycle events and emit canonical states to `127.0.0.1:5055`.
   - Must contain no hardware/serial logic and must never log private prompts, source code, or tool arguments.

2. **Desktop Backend Layer (`desktop/beacon_service.py`)**
   - Owns all USB serial communication, device detection, reconnection, and state restoration.
   - Accepts seven logical states over UDP (`idle`, `thinking`, `working`, `permission`, `error`, `done`, `offline`) and maps `thinking` → `working` before transmitting `STATE <state>\n` to the ESP32.

3. **GUI / System Tray Layer (Planned — Not Yet Implemented)**
   - Will provide user-facing status/control without blocking the GUI thread.

4. **Firmware Layer (`firmware/AI_Agent_Beacon.ino`)**
   - Runs on ESP32 DevKit (`115200` baud) with SH1106 OLED and GPIO 25 buzzer.
   - Supports six physical states (`idle`, `working`, `done`, `error`, `permission`, `offline`) plus aliases (`happy`, `finished`, `needs_permission`, `needs-permission`, `disconnected`).

5. **Packaging & Installer Layer (`installer/` — Not Yet Implemented)**
   - Will package the desktop service into a standalone Windows installer without requiring customers to install Python, Node.js, or Arduino IDE.

---

## 3. Phase 1 Verification Summary

- **Firmware Consolidation:** `firmware/AI_Agent_Beacon.ino` is verified identical (SHA256 `B19CC7F7AE2E546165BDAD91ACC6A4E38C505924F4C0890669270C44CB1A4F20`) to the original working firmware; duplicate root `.ino` was removed.
- **Firmware Compilation:** Compiled cleanly via `arduino-cli compile --fqbn esp32:esp32:esp32` (exit code `0`; 330,558 bytes / 25% program storage, 24,116 bytes / 7% dynamic memory).
- **Backend Unit Tests:** All 4 unit tests in `desktop/tests/test_beacon_service.py` pass (`python -B -m unittest discover -s desktop\tests -t desktop -v`).

---

## 4. Outstanding Items & Limitations

- **Physical Hardware Verification (Phase 1):** Not yet performed on physical ESP32 hardware after consolidation (no ESP32 connected to COM ports during Phase 1).
- **Antigravity Integration:** Not yet implemented (`antigravity-plugin/` is empty).
- **Windows GUI & Installer:** Not yet implemented (`installer/` is empty).
- **Protocol Health Check:** `PING`/`PONG` and serial `ACK` are not implemented; connection monitoring relies on USB VID/PID polling.

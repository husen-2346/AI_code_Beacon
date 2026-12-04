# AI Agent Beacon

An ambient desktop hardware status monitor for **Google Antigravity**. Powered by an ESP32 DevKit with a 128×64 SH1106 OLED display and piezo buzzer, the beacon mirrors your agent's live state with animated expressions, an elapsed working timer, and non-blocking audio alerts.

---

## Hardware Specifications

- **Microcontroller:** ESP32 DevKit (CP210x USB-to-UART, `VID 0x10C4` / `PID 0xEA60`)
- **Display:** 128×64 SH1106 I2C OLED (`0x3C`)
  - **SDA:** GPIO 21
  - **SCL:** GPIO 22
- **Buzzer:** GPIO 25
- **Serial Baud Rate:** `115200`

---

## Architecture

```mermaid
flowchart LR
    AG["Google Antigravity"] -->|JSON via stdin| HOOKS["Plugin Hooks (hooks.json)"]
    HOOKS -->|Windows cmd| HELPER["AntigravityBeaconHelper.exe"]
    HELPER -->|UDP 127.0.0.1:5055| BACKEND["Desktop Backend (BeaconService)"]
    BACKEND -->|USB Serial 115200| ESP["ESP32 Firmware"]
    ESP --> OLED["SH1106 OLED (Expressions + Timer)"]
    ESP --> BUZZ["GPIO 25 Buzzer (Alerts)"]
```

---

## Features & Verification Status

### Implemented (Phases 1–5)
- **ESP32 Firmware (`firmware/AI_Agent_Beacon.ino`):** Animated eyes and facial expressions, `MM:SS` working timer, non-blocking buzzer patterns, and six states (`IDLE`, `WORKING`, `DONE`, `ERROR`, `PERMISSION`, `OFFLINE`).
- **Google Antigravity Plugin (`antigravity-plugin/`):** Captures `SessionStart`, `PreInvocation`, `PostToolUse`, and `Stop` lifecycle events via standalone `AntigravityBeaconHelper.exe` (no Python or Node.js required on customer machines).
- **Windows System Tray App (`desktop/app/` & `desktop/core/`):** PySide6 tray icon, live dashboard, 5-step guided Setup Wizard, Settings dialog, automatic CP210x detection with manual COM port fallback, and `THINKING` → `WORKING` mapping.
- **Standalone Windows Installer (`installer/`):** PyInstaller one-folder desktop bundle (`AI-Agent-Beacon.exe`), one-file hook helper (`AntigravityBeaconHelper.exe`), and Inno Setup 6 per-user installer (`AI-Agent-Beacon-Setup.exe`).

### Verified vs. Unverified
- **Verified (Automated & Build):** ESP32 firmware compiles cleanly (`arduino-cli`, `esp32:esp32:esp32`); `27/27` automated unit/GUI/packaging tests pass (`16` desktop/GUI/packaging + `11` plugin); PyInstaller and Inno Setup builds succeed.
- **Not Yet Physically Verified:** Clean Windows 10/11 x64 machine installation (without Python), live end-to-end Antigravity hook execution with `AntigravityBeaconHelper.exe`, and physical ESP32 hardware testing of the consolidated Phase 1–5 pipeline.

---

## Project Structure

```text
AI-Beacon/
├── antigravity-plugin/
│   ├── hooks.json                    # Antigravity lifecycle hook definitions
│   ├── plugin.json                   # Plugin manifest
│   ├── README.md
│   ├── scripts/
│   │   └── beacon_hook.py            # Hook adapter source (packaged to AntigravityBeaconHelper.exe)
│   └── tests/
│       └── test_beacon_hook.py       # 11 plugin unit tests
├── desktop/
│   ├── app/                          # PySide6 tray, dashboard, setup wizard, settings
│   ├── core/                         # Backend service, serial, device, config, plugin, logging
│   ├── beacon_service.py             # Standalone CLI UDP-to-serial service
│   ├── requirements.txt              # pyserial>=3.5, PySide6>=6.6
│   ├── logs/
│   └── tests/                        # 16 backend, GUI, and packaging tests
├── docs/
│   ├── ANTIGRAVITY_INTEGRATION.md    # Antigravity hook contract & mappings
│   ├── FRIEND_TESTING_GUIDE.md       # End-user Windows & physical hardware testing guide
│   ├── REPOSITORY_AUDIT.md           # Repository inventory & status
│   ├── SERIAL_PROTOCOL.md            # Serial protocol & hardware spec
│   ├── WINDOWS_DESKTOP_APP.md        # Desktop app architecture & lifecycle
│   └── WINDOWS_INSTALLATION.md       # Installer & troubleshooting guide
├── firmware/
│   └── AI_Agent_Beacon.ino           # Canonical ESP32 SH1106 + buzzer firmware
├── installer/
│   ├── AI-Agent-Beacon.iss           # Inno Setup 6 per-user Windows installer script
│   └── scripts/                      # PyInstaller specs & build.ps1
├── progress.md                       # Phase-by-phase implementation & verification log
├── README.md
└── LICENSE
```

---

## Windows Installation (End Users)

> **Note:** `AI-Agent-Beacon-Setup.exe` is built locally and has not yet been published to GitHub Releases. Obtain the installer directly from the project maintainer.

1. Run `AI-Agent-Beacon-Setup.exe` on Windows 10 or Windows 11 (64-bit).
2. Connect your ESP32 AI Agent Beacon via a USB data cable.
3. Launch **AI Agent Beacon** and follow the 5-step Setup Wizard.
4. Open Google Antigravity and work normally.

For detailed instructions, see:
- [Windows Installation Guide](docs/WINDOWS_INSTALLATION.md)
- [Friend Testing Guide](docs/FRIEND_TESTING_GUIDE.md)

---

## Known Limitations

- **Unsigned Binaries:** The installer and executables are not digitally code-signed; Windows SmartScreen may show an "Unknown publisher" prompt on first run.
- **Antigravity State Coverage:** `SessionStart` (`IDLE`), `PreInvocation`/`PostToolUse` (`WORKING`), `Stop` (`DONE` on `NO_TOOL_CALL`), and `ERROR` are supported. `PERMISSION` and `OFFLINE` are not triggered by Antigravity `hooks.json` events.
- **Pending Verification:** Clean-machine Windows installation and physical end-to-end hardware testing are still pending.

---

## Developer Setup (From Source)

1. Install Python dependencies:
   ```powershell
   pip install -r desktop\requirements.txt
   ```
2. Run the PySide6 desktop app:
   ```powershell
   python desktop\app\main.py
   ```
3. Run the automated test suite:
   ```powershell
   python -B -m unittest discover -s desktop\tests -t desktop -v
   python -B -m unittest discover -s antigravity-plugin\tests -t antigravity-plugin -v
   ```
4. Build executables and installer (requires `pyinstaller` and Inno Setup 6):
   ```powershell
   powershell -ExecutionPolicy Bypass -File installer\scripts\build.ps1
   ```

---

## License

This project is licensed under the [MIT License](LICENSE).

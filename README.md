# AI Agent Beacon

An ambient desktop hardware status monitor for AI coding agents. Powered by an ESP32 DevKit with a 128×64 SH1106 OLED display and piezo buzzer, the beacon mirrors your agent's live state with animated expressions, an elapsed working timer, and non-blocking audio alerts.

---

## Hardware Specifications

- **Microcontroller:** ESP32 DevKit (CP210x USB-to-UART, `VID 0x10C4` / `PID 0xEA60`)
- **Display:** 128×64 SH1106 I2C OLED (`0x3C`)
  - **SDA:** GPIO 21
  - **SCL:** GPIO 22
- **Buzzer:** GPIO 25
- **Serial Baud Rate:** `115200`

---

## Features

- **Animated OLED Expressions:** Smooth eye blinking, gaze tracking, antenna animations, and state-specific facial expressions.
- **Supported Firmware States:**
  - `IDLE` — Ready and waiting.
  - `WORKING` — Active execution with an elapsed `MM:SS` timer.
  - `DONE` — Task completed (two-tone chime).
  - `ERROR` — Error alert (triple beep).
  - `PERMISSION` — Waiting for user approval (double beep).
  - `OFFLINE` — Disconnected state (low tone).
- **Desktop Backend Mapping:** The local UDP listener (`127.0.0.1:5055`) accepts seven logical states (`idle`, `thinking`, `working`, `permission`, `error`, `done`, `offline`) and maps `THINKING` → `WORKING` before sending commands to the ESP32.
- **Non-Blocking Buzzer Patterns:** Audio alerts run asynchronously without stalling OLED animations.
- **Automatic USB Reconnection:** Detects ESP32 connect/disconnect events and restores the latest state upon reconnection.

---

## Project Structure

```text
AI-Beacon/
│
├── desktop/
│   ├── beacon_service.py             # Python UDP listener & ESP32 serial service
│   ├── requirements.txt              # Python dependencies (pyserial)
│   ├── logs/                         # Runtime log directory
│   └── tests/
│       └── test_beacon_service.py    # Backend unit tests
│
├── firmware/
│   └── AI_Agent_Beacon.ino           # Canonical ESP32 SH1106 + buzzer firmware
│
├── docs/
│   ├── ANTIGRAVITY_INTEGRATION.md    # Antigravity lifecycle hook specification
│   ├── REPOSITORY_AUDIT.md           # Architecture & repository status audit
│   ├── SERIAL_PROTOCOL.md            # Serial & UDP protocol specification
│   ├── WINDOWS_DESKTOP_APP.md        # Desktop tray & wizard documentation
│   └── WINDOWS_INSTALLATION.md       # Windows installer & packaging guide
│
├── antigravity-plugin/               # Antigravity lifecycle hook plugin & helper
├── installer/                        # PyInstaller specs, build script, and Inno Setup script
├── progress.md                       # Phase-by-phase implementation & verification log
├── README.md
└── LICENSE
```

---

## Developer Setup

> **Note:** The steps below are for **local development**. A standalone customer-facing Windows installer (which will not require Python or Arduino IDE) and Antigravity plugin integration are planned for upcoming phases and are **not yet implemented**.

### 1. Flash the ESP32 Firmware

1. Open `firmware/AI_Agent_Beacon.ino` in the Arduino IDE (note: Arduino IDE/CLI expects the sketch to be inside a folder named `AI_Agent_Beacon` when compiling).
2. Select **ESP32 Dev Module** and your device's COM port.
3. Install the required libraries via Arduino Library Manager:
   - `Adafruit GFX Library`
   - `Adafruit SH110X`
4. Upload the sketch to your ESP32.

### 2. Run the Desktop Service

1. Navigate to `desktop/` and install dependencies:
   ```powershell
   cd desktop
   pip install -r requirements.txt
   ```
2. Start the PySide6 desktop tray application:
   ```powershell
   python desktop\app\main.py
   ```
   *(Or run the headless CLI service directly with `python desktop\beacon_service.py`.)*
3. Run the full test suite from the repository root:
   ```powershell
   python -B -m unittest discover -s desktop\tests -t desktop -v
   python -B -m unittest discover -s antigravity-plugin\tests -t antigravity-plugin -v
   ```

---

## Planned Roadmap (Not Yet Implemented)

- **Antigravity Integration (`antigravity-plugin/`):** Capture verified Antigravity lifecycle events and forward corresponding states to `127.0.0.1:5055`.
- **Windows GUI & Standalone Installer (`installer/`):** Package the desktop service so end users do not need Python, Node.js, or Arduino IDE.

---

## License

This project is licensed under the [MIT License](LICENSE).

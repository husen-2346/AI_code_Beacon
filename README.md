# AI Beacon

An ambient hardware status beacon for AI coding agents and autonomous workflows (such as Google Antigravity). The physical beacon (powered by an ESP32 microcontroller with an optional OLED display and LED indicators) mirrors the live state of your AI assistant (e.g., `idle`, `thinking`, `working`, `error`).

---

## Project Structure

```text
AI-Beacon/
│
├── desktop/
│   ├── beacon_service.py       # Python service monitoring agent state & managing ESP32 serial connection
│   ├── requirements.txt        # Python package dependencies
│   └── logs/                   # Runtime and connection logs
│
├── antigravity-plugin/         # Antigravity extension/plugin for agent lifecycle hooks
│
├── firmware/
│   └── AI_Agent_Beacon.ino     # Arduino/ESP32 firmware for OLED and status LEDs
│
├── installer/                  # Packaging and setup scripts
│
├── docs/                       # Documentation and schematics
│
├── README.md                   # Project documentation
└── LICENSE                     # Project license
```

---

## Features

- **Automatic Device Discovery**: Detects the ESP32 via USB Vendor/Product IDs (`0x10C4:0xEA60` CP210x or compatible) with automatic reconnection.
- **Real-Time Agent State Synchronization**:
  - `IDLE`: Agent is waiting for instructions.
  - `THINKING`: Agent is reasoning / planning.
  - `WORKING`: Agent is executing terminal commands, file edits, or subagent tasks.
  - `ERROR`: An issue or tool failure occurred.
- **Hardware Agnostic Feedback**: Supports I2C OLED displays (SSD1306) and onboard LED status blinking.

---

## Getting Started

### 1. Firmware Setup (ESP32)

1. Open `firmware/AI_Agent_Beacon.ino` in the Arduino IDE.
2. Select your board (e.g. **ESP32 Dev Module**) and correct COM port.
3. Install required libraries via Arduino Library Manager if using an OLED screen:
   - `Adafruit SSD1306`
   - `Adafruit GFX Library`
4. Upload the sketch to your ESP32 board.

### 2. Desktop Service Setup

1. Navigate to the `desktop` directory:
   ```powershell
   cd desktop
   ```
2. Install Python dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the desktop daemon:
   ```powershell
   python beacon_service.py
   ```

---

## License

This project is licensed under the [MIT License](LICENSE).
# AI_code_Beacon

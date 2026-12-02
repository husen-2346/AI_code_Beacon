# AI Agent Beacon — Serial Protocol Specification

**Canonical Firmware:** `firmware/AI_Agent_Beacon.ino`  
**Desktop Backend:** `desktop/beacon_service.py`

---

## 1. Hardware Configuration

- **Microcontroller:** ESP32 DevKit
- **Display:** 128×64 SH1106 I2C OLED (`Adafruit_SH1106G` via `Adafruit_GFX` and `Adafruit_SH110X`)
- **OLED I2C Address:** `0x3C`
- **I2C Pins:** SDA = `GPIO 21`, SCL = `GPIO 22` (400 kHz I2C clock)
- **Buzzer:** `GPIO 25` (non-blocking `tone()` / `noTone()` patterns)
- **USB-to-UART Bridge:** CP210x (`VID = 0x10C4`, `PID = 0xEA60`)

---

## 2. Baud Rate

- **Baud Rate:** `115200`

---

## 3. Serial Connection Format

- **Encoding:** ASCII
- **Framing:** Newline-delimited (`\n` or `\r`; desktop backend sends `\n`)
- **Case Sensitivity:** Commands are trimmed and lowercased by the firmware (`command.trim(); command.toLowerCase();`).
- **Max Line Length:** 64 characters; overlong lines are safely discarded by the firmware.
- **Command Prefix:** Commands must start with `STATE ` (case-insensitive).

---

## 4. Supported Firmware Commands

| Command | Canonical State | Display Label | Sub-label / Behavior |
| :--- | :--- | :--- | :--- |
| `STATE idle` | `STATE_IDLE` | `IDLE` | `READY` — Animated eyes with periodic blinking and gaze shifts; silent. |
| `STATE working` | `STATE_WORKING` | `WORKING` | Animated dots + `MM:SS` elapsed timer (wraps at `99:59`); silent. |
| `STATE done` | `STATE_DONE` | `DONE` | `SUCCESS` — Happy arched eyes, smile, two-tone buzzer (`1400 Hz` → `1900 Hz`). |
| `STATE error` | `STATE_ERROR` | `ERROR` | `CHECK` — Warning triangle, frown, initial shake, triple beep (`700 Hz`). |
| `STATE permission` | `STATE_PERMISSION` | `PERMISSION` | `ALLOW?` — Upward gaze, approval badge, double beep (`1800 Hz`). |
| `STATE offline` | `STATE_OFFLINE` | `OFFLINE` | `NO LINK` — Closed sleepy eyes, hollow antenna tip, `X` mark, long low beep (`500 Hz`). |

---

## 5. Supported Firmware Aliases

The firmware accepts the following state aliases in `STATE <alias>`:

| Alias | Mapped Firmware State |
| :--- | :--- |
| `happy` | `done` |
| `finished` | `done` |
| `needs_permission` | `permission` |
| `needs-permission` | `permission` |
| `disconnected` | `offline` |

---

## 6. Firmware vs. Desktop-Supported States (`THINKING` → `WORKING` Mapping)

The desktop backend (`desktop/beacon_service.py`) accepts **seven** agent states over local UDP (`127.0.0.1:5055`):

- `idle`, `thinking`, `working`, `permission`, `error`, `done`, `offline`

The ESP32 firmware supports **six** physical states (`idle`, `working`, `done`, `error`, `permission`, `offline`) and does **not** have a separate `STATE thinking` state.

- **Mapping Rule:** `desktop/beacon_service.py` maps `thinking` → `working` via `map_state_for_firmware()` before transmitting over USB serial.
- **Result:** The ESP32 only ever receives supported `STATE <state>\n` commands, and `thinking` activates the `WORKING` display and `MM:SS` timer without modifying hardware behavior.

---

## 7. Repeated Identical State Commands

- If the firmware receives a `STATE <x>` command that resolves to the **same** `BeaconState` as `currentState`, `setState()` returns immediately (`if (newState == currentState) return;`).
- **Effect:** Repeated identical commands do **not** restart the `WORKING` `MM:SS` timer, do **not** replay the buzzer pattern, and do **not** reset OLED animations.

---

## 8. Invalid Command Behavior

- **Lines not starting with `state `** (after trim/lowercase): Silently ignored (`if (!command.startsWith("state ")) return;`).
- **`STATE <unknown>`** (unrecognized state name): Firmware prints `Unknown state: <requestedState>` over serial and leaves `currentState` unchanged.
- **Desktop UDP invalid state:** `desktop/beacon_service.py` logs `Ignored invalid state: <message>` and does not forward anything to serial.

---

## 9. Startup Behavior

1. On power-up or serial connect (ESP32 reset), the firmware initializes `Serial` at `115200` baud, silences `GPIO 25`, initializes the SH1106 OLED at `0x3C` (halting in an infinite loop with an error message if OLED init fails), and displays `"AI AGENT BEACON / Starting..."` in `STATE_STARTUP`.
2. It prints the ready banner and supported command list to serial (`AI Agent Beacon ready.`).
3. After `1200 ms`, `updateAnimation()` automatically transitions from `STATE_STARTUP` to `STATE_IDLE`.
4. The desktop service waits `STARTUP_DELAY` (`3` seconds) after opening the serial port, flushes the input buffer, and sends `STATE <current_state>` (mapped for firmware) to synchronize the display.

---

## 10. Health-Check Mechanism (`PING` / `PONG`)

- **Not Implemented:** Neither `firmware/AI_Agent_Beacon.ino` nor `desktop/beacon_service.py` implements `PING`/`PONG` or `ACK` responses.
- Connection health is monitored by `desktop/beacon_service.py` via periodic USB port polling (`detect_esp32()` matching `VID=0x10C4`, `PID=0xEA60`) and `connection.is_open` checks.

---

## 11. Known Limitations

- **No Hardware Flow Control or Serial ACK:** Serial writes are fire-and-forget; the desktop backend does not read serial responses from the ESP32.
- **Single USB Bridge ID:** `desktop/beacon_service.py` currently filters specifically for `VID=0x10C4, PID=0xEA60` (CP210x). Boards using CH340 or other USB-UART chips are not auto-detected without updating VID/PID configuration.
- **OLED Failure Halts Firmware:** If the SH1106 OLED fails `display.begin()`, `setup()` enters an infinite `while (true)` loop.

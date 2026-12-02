# AI Agent Beacon — Repository Audit & Architecture

**Audit Date:** 2026-12-02  
**Repository Root:** `AI-Beacon/`

---

## 1. Repository Inventory

| Path | Status | Description |
| :--- | :--- | :--- |
| `desktop/beacon_service.py` | Active (160 lines) | Python desktop service: local UDP listener (`127.0.0.1:5055`), state validation, ESP32 USB serial detection (`VID 0x10C4`, `PID 0xEA60`), auto-reconnection, and state restoration. |
| `desktop/requirements.txt` | Active | Lists `pyserial>=3.5`. |
| `desktop/logs/` | Empty directory | Intended for runtime/connection logs. |
| `firmware/AI_Agent_Beacon.ino` | Placeholder / Basic (134 lines) | Basic SSD1306 OLED + GPIO 2 LED sketch supporting `STATE <state>` and `PING`. |
| `AI_Agent_Beacon_Buzzer_Timer__5_.ino` | Active Firmware (605 lines, at root) | Full ESP32 + 128x64 SH1106 I2C OLED (`SDA=21`, `SCL=22`) + Buzzer (`GPIO 25`) firmware with animated eyes, non-blocking buzzer patterns, and `MM:SS` working timer. |
| `antigravity-plugin/` | Empty directory | Planned Antigravity adapter/plugin layer for capturing agent lifecycle events. |
| `installer/` | Empty directory | Planned Windows packaging and installer scripts (no customer Python/Node/Arduino IDE requirement). |
| `docs/` | Active directory | Project documentation (contains this audit). |
| `progress.md` | Active | Phase-by-phase implementation and verification log (currently through Phase 2). |
| `README.md` | Active | Project overview, structure, and manual setup instructions. |
| `LICENSE` | Active | MIT License. |

---

## 2. Target Layered Architecture

To keep the system maintainable, testable, and compliant with project engineering rules, responsibilities are separated into distinct layers:

1. **Plugin / Adapter Layer (`antigravity-plugin/`)**
   - Captures verified Antigravity lifecycle events.
   - Maps verified events to canonical beacon states and transmits them to the local UDP endpoint (`127.0.0.1:5055`).
   - Must **not** contain hardware/serial logic or expose private prompts, source code, or tool arguments in logs.

2. **Desktop Backend Layer (`desktop/`)**
   - Owns all hardware communication (USB port discovery, serial connection lifecycle, reconnection, and serial protocol framing).
   - Listens on UDP (`127.0.0.1:5055`) for state updates, validates against allowed states, tracks `current_state`, and forwards `STATE <state>\n` to the ESP32.
   - Must remain decoupled from Antigravity-specific event schemas and non-blocking for any future GUI/tray layer.

3. **GUI / System Tray Layer (Planned, `desktop/`)**
   - Optional user-facing status/control interface.
   - Must never block the GUI thread; communicates with the backend asynchronously.

4. **Firmware Layer (`firmware/`)**
   - Runs on ESP32 and renders state animations, working timer, and buzzer alerts based on serial commands.
   - Must maintain a consistent newline-delimited ASCII serial protocol.

5. **Packaging & Installer Layer (`installer/`)**
   - Bundles the desktop service into a standalone Windows executable/installer so end users do not need Python, Node.js, or Arduino IDE installed.

---

## 3. Communication Protocols

### 3.1 Local UDP Protocol (Plugin → Desktop Backend)
- **Bind Address:** `127.0.0.1:5055`
- **Payload:** UTF-8 string, case-insensitive, trimmed. Accepts `<state>` or `state <state>`.
- **Currently Validated States in `desktop/beacon_service.py`:**
  - `idle`, `thinking`, `working`, `permission`, `error`, `done`, `offline`

### 3.2 ESP32 Serial Protocol (Desktop Backend → ESP32)
- **Transport:** USB Serial (CP210x `VID=0x10C4`, `PID=0xEA60`), `115200` baud, ASCII, newline-terminated (`\n`).
- **Command Format:** `STATE <state>\n`
- **Supported States in `AI_Agent_Beacon_Buzzer_Timer__5_.ino`:**
  - `idle` — Ready state, silent, animated eyes.
  - `working` — Active state, silent, displays `MM:SS` working timer.
  - `done` (aliases: `happy`, `finished`) — Two-tone buzzer, `SUCCESS` label.
  - `error` — Triple beep buzzer, `CHECK` label.
  - `permission` (aliases: `needs_permission`, `needs-permission`) — Double beep buzzer, `ALLOW?` label.
  - `offline` (alias: `disconnected`) — Long low beep buzzer, `NO LINK` label.

---

## 4. Identified Gaps & Technical Debt

1. **Firmware File Placement & Divergence:**
   - The production-featured firmware (`AI_Agent_Beacon_Buzzer_Timer__5_.ino`) resides in the repository root rather than `firmware/`, while `firmware/AI_Agent_Beacon.ino` is a simpler SSD1306/LED sketch.
   - *Action:* Consolidate or clearly designate the active firmware inside `firmware/` without breaking existing working functionality.

2. **State Set Mismatch (`thinking`):**
   - `desktop/beacon_service.py` includes `"thinking"` in `VALID_STATES`, whereas `AI_Agent_Beacon_Buzzer_Timer__5_.ino` does not recognize `STATE thinking` and prints `Unknown state: thinking`.
   - *Action:* Either map `thinking` to `working` in the adapter/backend or add explicit `thinking` handling in firmware while keeping the serial protocol consistent.

3. **Lack of Type Hints & Modularity in `desktop/beacon_service.py`:**
   - Public functions (`detect_esp32`, `send_state`, `close_serial`, `run_service`) currently lack Python type annotations, and UDP/serial handling are combined inside `run_service()`.

4. **Missing Automated Test Suite:**
   - No unit or integration tests exist yet for state validation, UDP parsing, serial mocking, or reconnection logic.

5. **Empty Integration & Packaging Layers:**
   - `antigravity-plugin/`, `installer/`, and `desktop/logs/` are currently empty.

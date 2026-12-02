### Phase 1: Firmware and Serial Protocol Stabilization

**Implemented:**
- Consolidated the authoritative SH1106 OLED + buzzer + `MM:SS` timer firmware from `AI_Agent_Beacon_Buzzer_Timer__5_.ino` into `firmware/AI_Agent_Beacon.ino` (byte-for-byte identical, SHA256 `B19CC7F7AE2E546165BDAD91ACC6A4E38C505924F4C0890669270C44CB1A4F20`) and removed the duplicate root-level `.ino` file.
- Updated `desktop/beacon_service.py` to map `thinking` to `working` via `map_state_for_firmware()`, added `parse_udp_state()` helper, and added type hints to all public functions.
- Created `docs/SERIAL_PROTOCOL.md` documenting hardware configuration, baud rate, framing, supported states/aliases, `thinking` → `working` mapping, repeated/invalid command behavior, startup sequence, and known limitations.
- Added automated unit tests in `desktop/tests/test_beacon_service.py` for UDP state parsing, `thinking` → `working` mapping, and serial command formatting.

**Tested and verified:**
- Static inspection & SHA256 comparison: `firmware/AI_Agent_Beacon.ino` matches `AI_Agent_Beacon_Buzzer_Timer__5_.ino` identically, preserving SH1106 (`0x3C`, SDA=21, SCL=22), buzzer (`GPIO 25`), `115200` baud, all 6 states, all aliases, `MM:SS` timer, and non-blocking buzzer/OLED animations.
- Compilation (`arduino-cli compile --fqbn esp32:esp32:esp32`): Passed with exit code 0 (330,558 bytes / 25% program storage, 24,116 bytes / 7% dynamic memory).
- Backend unit tests (`python -m unittest discover -s desktop\tests -t desktop -v`): 4/4 tests passed.

**Not tested:**
- Physical ESP32 hardware verification (no ESP32 device was connected to any COM port during this phase).

**Known issues:**
- `PING`/`PONG` and serial `ACK` are not implemented; desktop service relies on USB VID/PID polling (`0x10C4:0xEA60`) without reading serial responses.
- `arduino-cli` requires the `.ino` filename to match its parent directory name when compiling directly, so compilation was executed by copying `firmware/AI_Agent_Beacon.ino` into a matching scratch `AI_Agent_Beacon` folder.

**Next phase:**
- Antigravity integration — inspect actual lifecycle hooks and payloads, then build the adapter.

---

### Phase 1: Firmware and Serial Protocol Stabilization

**Implemented:**
- Consolidated the authoritative SH1106 OLED + buzzer + `MM:SS` timer firmware from `AI_Agent_Beacon_Buzzer_Timer__5_.ino` into `firmware/AI_Agent_Beacon.ino` (byte-for-byte identical, SHA256 `B19CC7F7AE2E546165BDAD91ACC6A4E38C505924F4C0890669270C44CB1A4F20`) and removed the duplicate root-level `.ino` file.
- Updated `desktop/beacon_service.py` to map `thinking` to `working` via `map_state_for_firmware()`, added `parse_udp_state()` helper, and added type hints to all public functions.
- Created `docs/SERIAL_PROTOCOL.md` documenting hardware configuration, baud rate, framing, supported states/aliases, `thinking` → `working` mapping, repeated/invalid command behavior, startup sequence, and known limitations.
- Added automated unit tests in `desktop/tests/test_beacon_service.py` for UDP state parsing, `thinking` → `working` mapping, and serial command formatting.

**Tested and verified:**
- Static inspection & SHA256 comparison: `firmware/AI_Agent_Beacon.ino` matches `AI_Agent_Beacon_Buzzer_Timer__5_.ino` identically, preserving SH1106 (`0x3C`, SDA=21, SCL=22), buzzer (`GPIO 25`), `115200` baud, all 6 states, all aliases, `MM:SS` timer, and non-blocking buzzer/OLED animations.
- Compilation (`arduino-cli compile --fqbn esp32:esp32:esp32`): Passed with exit code 0 (330,558 bytes / 25% program storage, 24,116 bytes / 7% dynamic memory).
- Backend unit tests (`python -m unittest discover -s desktop\tests -t desktop -v`): 4/4 tests passed.

**Not tested:**
- Physical ESP32 hardware verification (no ESP32 device was connected to any COM port during this phase).

**Known issues:**
- `PING`/`PONG` and serial `ACK` are not implemented; desktop service relies on USB VID/PID polling (`0x10C4:0xEA60`) without reading serial responses.
- `arduino-cli` requires the `.ino` filename to match its parent directory name when compiling directly, so compilation was executed by copying `firmware/AI_Agent_Beacon.ino` into a matching scratch `AI_Agent_Beacon` folder.

**Next phase:**
- Antigravity integration — inspect actual lifecycle hooks and payloads, then build the adapter.

---

### Phase 2: UDP Communication — COMPLETED

**Implemented:**
- Added a local UDP listener to `desktop/beacon_service.py`.
- UDP server listens on `127.0.0.1:5055`.
- Added validation for supported agent states.
- Forwarded received states to ESP32 through USB serial.
- Preserved the latest state during USB disconnection.
- Restored the latest state after ESP32 reconnection.
- Preserved existing USB device detection and reconnection functionality.

**Tested and verified:**
- All seven supported states: IDLE, THINKING, WORKING, PERMISSION, ERROR, DONE and OFFLINE.
- Invalid state rejection.
- UDP-to-serial communication.
- OLED state updates.
- USB disconnection and automatic reconnection.
- Latest-state restoration after reconnection.

**Status:** Completed and tested on Windows with Python 3.13.7, PySerial 3.5 and ESP32 on COM7.

**Next phase:** Antigravity integration — capture actual AI agent lifecycle events and transmit corresponding states to the local UDP service.

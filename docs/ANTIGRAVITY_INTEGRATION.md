# Google Antigravity Integration — AI Agent Beacon

**Plugin Directory:** `antigravity-plugin/`  
**Hook Adapter:** `antigravity-plugin/scripts/beacon_hook.py`  
**Target Desktop Endpoint:** `127.0.0.1:5055` (UDP)

---

## 1. Official Antigravity Hook & Plugin Specifications

Based on Antigravity's customization documentation (`hooks.json` and `plugin.json`):

- **Hook Execution Model:** Command hooks (`"type": "command"`) execute synchronously via `cmd /c` on Windows (`sh -c` on Unix) with the working directory set to the directory containing `hooks.json`.
- **Input / Output Contract:** Antigravity passes a camelCase JSON payload on `stdin` and reads a JSON response object from `stdout` (returning `{}` for pass-through / no-op).
- **Plugin Manifest (`plugin.json`):** Declares `name`, `displayName`, `version`, `description`, and `repository`. `hooks.json` is placed directly at the plugin root (`antigravity-plugin/hooks.json`).

---

## 2. Supported Lifecycle Events & Payload Fields

| Hook Event | Structure in `hooks.json` | Payload Fields Used | Mapped Beacon State |
| :--- | :--- | :--- | :--- |
| `SessionStart` | Flat handler list | `hookEventName` | `idle` |
| `PreInvocation` | Flat handler list | `hookEventName` | `thinking` *(mapped to `working` by `desktop/beacon_service.py`)* |
| `PostToolUse` | Grouped (`"matcher": "*"`) | `hookEventName`, `error` (presence check only) | `error` if `error` is non-empty; otherwise `working` |
| `Stop` | Flat handler list | `hookEventName`, `terminationReason`, `error`, `fullyIdle` | `error` (`ERROR` or non-empty `error`), `done` (`NO_TOOL_CALL` and `fullyIdle` not `false`), `idle` (`USER_CANCELED`) |

---

## 3. Unsupported or Unmapped Events & States

- **`PERMISSION`:** Antigravity's `hooks.json` does **not** provide a permission-prompt notification event (`PreToolUse` is a gating hook that *returns* `"decision": "ask"`, not an event fired when the UI asks the user). The plugin therefore never infers `permission` from tool execution.
- **`OFFLINE`:** Antigravity does not provide a `SessionEnd` or shutdown hook in `hooks.json`; `offline` is not emitted by the plugin.
- **Ambiguous `Stop` Reasons:** `MAX_INVOCATIONS`, `MAX_FORCED_INVOCATIONS`, `MAX_TOKEN_BUDGET_EXCEEDED`, `TERMINAL_STEP_TYPE`, `TERMINAL_CUSTOM_HOOK`, and `INJECTED_RESPONSE` are ignored (return `None`) rather than falsely emitting `done`.
- **`PostInvocation` & `PreToolUse`:** Not registered to avoid redundant UDP traffic and to ensure the plugin never interferes with tool gating decisions.

---

## 4. Plugin Directory Structure

```text
antigravity-plugin/
├── plugin.json
├── hooks.json
├── README.md
├── scripts/
│   └── beacon_hook.py
└── tests/
    ├── __init__.py
    └── test_beacon_hook.py
```

---

## 5. Development Installation & Removal

### Installation (Development Testing)
1. Start the desktop backend:
   ```powershell
   python desktop\beacon_service.py
   ```
2. Copy or symlink `antigravity-plugin/` into your Antigravity plugin discovery directory:
   - **Workspace-scoped:** `<workspace>\.agents\plugins\ai-agent-beacon\`
   - **Global (machine-local):** `%USERPROFILE%\.gemini\config\plugins\ai-agent-beacon\`
3. Verify the plugin is enabled in Antigravity Customizations.

### Removal
- Delete the `ai-agent-beacon` directory from `.agents\plugins\` or `%USERPROFILE%\.gemini\config\plugins\`, or disable it in Antigravity Customizations.

---

## 6. Windows Helper Executable Requirements

For customer distribution (without requiring Python, Node.js, or Arduino IDE):
- `antigravity-plugin/scripts/beacon_hook.py` uses **only Python standard library modules** (`json`, `logging`, `socket`, `sys`, `typing`).
- It can be compiled into a standalone Windows binary (`beacon-hook.exe`) using PyInstaller (e.g., `pyinstaller --onefile --name beacon-hook antigravity-plugin/scripts/beacon_hook.py`) and referenced in `hooks.json` as `"command": "beacon-hook.exe"`.
- **Status:** The standalone `.exe` has **not** been built or packaged in Phase 3; that belongs to the Windows packaging/installer phase.

---

## 7. UDP Protocol & Security Considerations

- **Endpoint:** Loopback only (`127.0.0.1:5055`). `send_udp_state()` explicitly rejects any non-loopback host and any state outside `VALID_STATES`.
- **Non-Blocking Behavior:** Socket timeout is `0.2s`; if `beacon_service.py` is stopped, `beacon_hook.py` still writes `{}` to `stdout` and exits `0` so Antigravity is never blocked.
- **Privacy & Redaction:** `sanitize_event_summary()` strips `lastUserInput`, `toolCall.args`, `transcriptPath`, `workspacePaths`, `cwd`, and `error` text. No prompts, source code, tool arguments, or credentials are logged or transmitted.
- **No Shell Execution from Payloads:** The adapter never executes commands or paths from incoming JSON payloads.

---

## 8. Real Integration Testing Procedure

1. Flash `firmware/AI_Agent_Beacon.ino` to the ESP32 and connect via USB.
2. Run `python desktop\beacon_service.py` and confirm ESP32 connection.
3. Install `antigravity-plugin/` into `%USERPROFILE%\.gemini\config\plugins\ai-agent-beacon\`.
4. Start an Antigravity session (verify `IDLE`), submit a task (verify `WORKING` + `MM:SS` timer), let it complete (`DONE`), and stop `beacon_service.py` mid-session to confirm Antigravity continues operating normally.

# AI Agent Beacon — Friend Testing Guide (Windows 10 / 11)

Welcome! This guide walks you through installing **AI Agent Beacon** on Windows, connecting your physical ESP32 beacon, and testing it with **Google Antigravity**.

You do **not** need Python, Node.js, Arduino IDE, or any developer tools.

---

## How It Works

```mermaid
flowchart LR
    AG["Google Antigravity"] --> HOOKS["Plugin Hooks"]
    HOOKS --> HELPER["AntigravityBeaconHelper.exe"]
    HELPER -->|"Local UDP (127.0.0.1:5055)"| APP["AI Agent Beacon Desktop App"]
    APP -->|"USB Serial (115200)"| ESP["ESP32 Beacon"]
    ESP --> OLED["OLED Screen (Face + Timer)"]
    ESP --> BUZZ["Buzzer (Alerts)"]
```

## Installation & Testing Flow

```mermaid
flowchart TD
    A["1. Run AI-Agent-Beacon-Setup.exe"] --> B["2. Plug in ESP32 via USB Data Cable"]
    B --> C["3. Launch AI Agent Beacon & Complete Setup Wizard"]
    C --> D["4. Click Test Beacon"]
    D --> E["5. Open/Restart Google Antigravity"]
    E --> F["6. Run End-to-End Checklist & Send Feedback"]
```

---

## A. Before Starting

Make sure you have:
1. A **Windows 10 or Windows 11 (64-bit)** PC.
2. Your assembled **ESP32 AI Agent Beacon** (do **not** open or rewire the enclosure).
3. A **USB data cable** (some thin charging-only cables cannot transfer data — use a known data cable).
4. **Google Antigravity** installed on your PC.
5. The installer file **`AI-Agent-Beacon-Setup.exe`** (shared directly with you, as it is not yet published as a public GitHub Release).

---

## B. Install the Application

1. Double-click **`AI-Agent-Beacon-Setup.exe`**.
2. **If Windows SmartScreen appears** ("Windows protected your PC" / "Unknown publisher"):
   - This is expected because the test installer is not yet code-signed.
   - Click **More info**, then click **Run anyway**.
3. Follow the installer prompts:
   - Installs to your user folder (`%LOCALAPPDATA%\Programs\AI Agent Beacon\`) — no administrator password needed.
   - Optionally check **Create a desktop icon**.
   - Keep **Launch AI Agent Beacon** checked on the final screen and click **Finish**.
4. You can also launch **AI Agent Beacon** anytime from the **Windows Start Menu**.

---

## C. Connect the Physical Beacon

1. Plug your ESP32 beacon into a USB port on your PC.
2. When **AI Agent Beacon** opens for the first time, the **Setup Wizard** will start:
   - **Step 1 (Welcome):** Click **Next**.
   - **Step 2 (Connect Hardware):**
     - If your beacon is detected automatically, you will see `ESP32 beacon detected on COMx.` (where `x` is a number like `COM3` or `COM7`).
     - **If no device is detected:** Click **Scan USB Ports**. If a COM port appears in the dropdown, uncheck **Automatically detect supported ESP32 device**, select your COM port manually, and click **Next**.
   - **Step 3 (Test Hardware):**
     - Click **Test Beacon**.
     - **Desktop App:** Should report `Test command (STATE working) written to COMx.`
     - **OLED Screen:** Should switch to **`WORKING`** with animated dots and an **`MM:SS` timer** counting up.
     - **Buzzer:** **Silent** (`WORKING` is intentionally silent on the buzzer).
   - **Step 4 (Google Antigravity Integration):**
     - Click **Install / Repair Integration** (the installer also installs this automatically, so you can verify it says `Antigravity integration is installed and ready.`).
   - **Step 5 (Setup Summary):**
     - Review Hardware, Antigravity Plugin, and Background Service status, then click **Finish**.

---

## D. Antigravity Integration

- The installer places the plugin in `%USERPROFILE%\.gemini\config\plugins\ai-agent-beacon\` using `AntigravityBeaconHelper.exe` (no Python required).
- To check its status anytime, open the **AI Agent Beacon** dashboard or right-click the tray icon:
  - Look for **Antigravity Integration: Installed**.
- **If Google Antigravity was already open before you installed AI Agent Beacon**, restart Antigravity so it discovers the new plugin.
- **What states Antigravity triggers:**
  - Session starts → `IDLE`
  - Agent thinking / running tools → `WORKING`
  - Agent finishes a turn normally → `DONE`
  - Tool or execution error → `ERROR`
  - *Note:* `PERMISSION` and `OFFLINE` are not triggered by Antigravity hooks in this release.

---

## E. End-to-End Test Checklist

Please test each item below and mark **Pass** or **Fail**.

| # | Test | Action | Expected Desktop App Behavior | Expected OLED Behavior | Expected Buzzer Behavior | Result |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **App Startup** | Launch AI Agent Beacon from Start Menu | Dashboard opens (or tray icon appears); Background Service shows `Running (UDP 127.0.0.1:5055)` | Boots `Starting...` then settles on `IDLE` / `READY` | Silent | [ ] Pass / [ ] Fail |
| 2 | **USB Detection** | Plug in beacon via USB | Device Status shows `Beacon Connected` and a `COM` port | Shows `IDLE` / `READY` with blinking eyes | Silent | [ ] Pass / [ ] Fail |
| 3 | **Test Beacon** | Click **Test Beacon** on dashboard or tray menu | Green feedback: `Test command (STATE working) written to COMx.` | Shows `WORKING`, animated dots, and `MM:SS` timer | Silent | [ ] Pass / [ ] Fail |
| 4 | **Antigravity Session Start** | Open Antigravity and start a new conversation | Agent State shows `Waiting for Antigravity` | Shows `IDLE` / `READY` | Silent | [ ] Pass / [ ] Fail |
| 5 | **Agent Working** | Ask Antigravity to do a small task (e.g., list files or explain a file) | Agent State shows `Agent Working` | Shows `WORKING` + `MM:SS` timer | Silent | [ ] Pass / [ ] Fail |
| 6 | **Task Completion** | Wait for Antigravity to finish its response | Agent State shows `Task Completed` | Shows `DONE` / `SUCCESS` with happy eyes | Two-tone chime | [ ] Pass / [ ] Fail |
| 7 | **Error State** *(optional)* | Ask Antigravity to run a harmless failing command (e.g. `exit 1`) | Agent State shows `Error Detected` | Shows `ERROR` / `CHECK` with warning triangle | Triple beep | [ ] Pass / [ ] Fail |
| 8 | **USB Disconnect & Reconnect** | Unplug USB for 3s, then plug it back in | Shows `Beacon Disconnected`, then reconnects to `Beacon Connected` | Restores the latest state after reconnecting | Silent (unless restored state is `DONE`/`ERROR`) | [ ] Pass / [ ] Fail |
| 9 | **System Tray** | Click the `X` close button on the dashboard | Window hides to system tray; app keeps running; double-clicking tray icon reopens it | Continues updating normally | Normal alerts | [ ] Pass / [ ] Fail |
| 10 | **Restart Service** | Click **Restart Service** on dashboard or tray menu | Shows `Background service restarted.` and reconnects to COM port | Re-syncs to current state | Silent | [ ] Pass / [ ] Fail |
| 11 | **Uninstall** *(test last)* | Uninstall via Windows Settings → Apps → **AI Agent Beacon** | App closes, binaries/shortcuts removed, prompts whether to keep settings/logs | Stops receiving updates | Silent | [ ] Pass / [ ] Fail |

---

## F. Troubleshooting

### 1. Beacon Not Detected / COM Port Unavailable
- Try a different USB port and confirm you are using a **data** USB cable (not charging-only).
- Close any other app that might be using the COM port (e.g., serial monitor).
- Open **Settings**, uncheck **Automatically detect supported ESP32 device**, click **Refresh**, and select the COM port manually.

### 2. OLED Not Updating
- Check that the dashboard shows **Beacon Connected** and **Running (UDP 127.0.0.1:5055)**.
- Click **Test Beacon**. If the app says it wrote to `COMx` but the OLED never changes, note this in your feedback.

### 3. Buzzer Not Responding
- Remember: `IDLE` and `WORKING` (including **Test Beacon**) are **intentionally silent**!
- Only `DONE` (two-tone chime), `ERROR` (triple beep), `PERMISSION`, and `OFFLINE` play sounds.

### 4. Antigravity Not Triggering Updates
- Restart Google Antigravity after installing AI Agent Beacon.
- Open **Settings → Repair Integration**, then restart Antigravity again.
- Confirm **Enable Antigravity status updates** is checked in **Settings**.

### 5. Application Startup Failures & Sharing Logs
- Open **Settings → Open Log Folder** (or open `%LOCALAPPDATA%\AI Agent Beacon\logs\`).
- Attach **`beacon.log`** to your feedback. Logs do **not** contain your prompts, source code, or credentials.

---

## G. Feedback Template

Please copy and send back the filled template below:

```text
AI Agent Beacon — Test Feedback
-------------------------------
Windows Version (e.g., Windows 11 23H2):
Installer Result (Installed cleanly? SmartScreen seen?):
Hardware Detection (Auto-detected COMx or Manual COMx?):

Checklist Results:
1. App Startup:
2. USB Detection:
3. Test Beacon:
4. Antigravity Session Start:
5. Agent Working:
6. Task Completion:
7. Error State (if tested):
8. USB Disconnect & Reconnect:
9. System Tray:
10. Restart Service:
11. Uninstall:

Antigravity Integration Notes:
Errors Encountered (if any):
Attached Logs / Screenshots / Video:
```

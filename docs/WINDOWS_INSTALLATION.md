# AI Agent Beacon — Windows Installation & Packaging Guide

**Supported Platforms:** Windows 10 and Windows 11 (64-bit)  
**Target Agent:** Google Antigravity

---

## 1. Customer Installation

1. Download `AI-Agent-Beacon-Setup.exe`.
2. Double-click the installer (no administrator privileges or Python/Node.js/Arduino IDE installation required).
3. Choose whether to create a Desktop shortcut, then complete installation.
4. Connect your ESP32 AI Agent Beacon via USB.
5. Launch **AI Agent Beacon** from the Start Menu or Desktop shortcut and complete the guided setup wizard.

---

## 2. File, Configuration, and Log Locations

- **Application Directory (Per-User):** `%LOCALAPPDATA%\Programs\AI Agent Beacon\`
- **User Configuration:** `%APPDATA%\AI Agent Beacon\config.json`
- **Application Logs:** `%LOCALAPPDATA%\AI Agent Beacon\logs\beacon.log`
- **Antigravity Plugin Directory:** `%USERPROFILE%\.gemini\config\plugins\ai-agent-beacon\`
- **Plugin Backups:** `%USERPROFILE%\.gemini\config\plugins\.backups\`

---

## 3. Antigravity Plugin Behavior

- The installer (and the in-app Setup Wizard / Settings Repair button) copies `plugin.json`, `hooks.json`, `README.md`, and the standalone `scripts\AntigravityBeaconHelper.exe` into `%USERPROFILE%\.gemini\config\plugins\ai-agent-beacon\`.
- `hooks.json` is configured to invoke `scripts\AntigravityBeaconHelper.exe` directly, so Google Antigravity does **not** require Python or Node.js.
- Before replacing an existing `ai-agent-beacon` folder, a timestamped backup is created under `.backups\`.
- Unrelated Antigravity plugins are never modified or removed.
- If Antigravity is not installed yet, the desktop application still installs normally and you can install/repair the integration later from **Settings**.

---

## 4. Uninstallation

1. Open **Windows Settings → Apps → Installed apps** and uninstall **AI Agent Beacon** (or run the Start Menu uninstaller).
2. The uninstaller stops any running `AI-Agent-Beacon.exe` process, removes application binaries, removes Start Menu/Desktop shortcuts, removes the optional `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\AIAgentBeacon` startup entry, and removes only `ai-agent-beacon` from Antigravity's plugins folder.
3. User configuration (`%APPDATA%\AI Agent Beacon\`) and logs (`%LOCALAPPDATA%\AI Agent Beacon\`) are **preserved by default**, with an explicit confirmation prompt if you choose to delete them.

---

## 5. Troubleshooting

### Antivirus / Windows SmartScreen Warnings
- The installer and executables are **not** digitally code-signed. Windows SmartScreen or antivirus software may show an "Unknown publisher" warning on first run. Choose **More info → Run anyway** only if you trust the build source.

### USB Connection Issues
- Ensure your USB cable supports data (not power-only).
- Verify the ESP32 CP210x driver is recognized in Device Manager under **Ports (COM & LPT)**, or select the COM port manually in **Settings**.

### Antigravity Integration Not Updating Beacon
- Confirm **AI Agent Beacon** is running in the Windows system tray and shows **Running (UDP 127.0.0.1:5055)**.
- Open **Settings → Repair Integration** to verify `%USERPROFILE%\.gemini\config\plugins\ai-agent-beacon\hooks.json` and `scripts\AntigravityBeaconHelper.exe` are intact.

---

## 6. Known Limitations

- Installer and executables are unsigned (no code-signing certificate).
- Clean-machine verification on a fresh Windows 10/11 x64 environment without Python must be performed before public distribution.

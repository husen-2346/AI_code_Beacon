"""User-level configuration management for AI Agent Beacon."""

import json
import logging
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger("ai_beacon.config")

APP_DIR_NAME = "AI Agent Beacon"
CONFIG_FILE_NAME = "config.json"
RUN_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "AIAgentBeacon"


@dataclass
class AppConfig:
    """Persistent user preferences for the desktop application."""

    auto_detect: bool = True
    manual_port: Optional[str] = None
    start_with_windows: bool = False
    start_minimized: bool = False
    setup_completed: bool = False
    antigravity_enabled: bool = True


def get_config_path(base_dir: Optional[Path] = None) -> Path:
    """Return the user-level configuration file path."""
    if base_dir is not None:
        return base_dir / CONFIG_FILE_NAME
    app_data = os.environ.get("APPDATA")
    if app_data:
        return Path(app_data) / APP_DIR_NAME / CONFIG_FILE_NAME
    return Path.home() / ".ai_agent_beacon" / CONFIG_FILE_NAME


def load_config(config_path: Optional[Path] = None) -> AppConfig:
    """Load configuration from disk, falling back to defaults on missing or invalid JSON."""
    path = config_path if config_path is not None else get_config_path()
    if not path.exists():
        return AppConfig()

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            logger.warning("Configuration file is not a JSON object; using defaults.")
            return AppConfig()

        return AppConfig(
            auto_detect=bool(raw.get("auto_detect", True)),
            manual_port=raw.get("manual_port") if isinstance(raw.get("manual_port"), str) else None,
            start_with_windows=bool(raw.get("start_with_windows", False)),
            start_minimized=bool(raw.get("start_minimized", False)),
            setup_completed=bool(raw.get("setup_completed", False)),
            antigravity_enabled=bool(raw.get("antigravity_enabled", True)),
        )
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Failed to load configuration (%s); using defaults.", type(exc).__name__)
        return AppConfig()


def save_config(config: AppConfig, config_path: Optional[Path] = None) -> bool:
    """Persist configuration atomically to disk."""
    path = config_path if config_path is not None else get_config_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(asdict(config), indent=2), encoding="utf-8")
        tmp_path.replace(path)
        return True
    except OSError as exc:
        logger.error("Failed to save configuration: %s", exc)
        return False


def _default_autostart_command() -> str:
    """Return the platform-appropriate command to launch the app minimized."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    main_script = Path(__file__).resolve().parent.parent / "app" / "main.py"
    return f'"{sys.executable}" "{main_script}" --minimized'


def set_windows_autostart(enabled: bool, command: Optional[str] = None) -> tuple[bool, str]:
    """Configure HKCU Windows Run entry without requiring administrator privileges."""
    if sys.platform != "win32":
        return False, "Windows startup registration is only supported on Windows."

    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                launch_cmd = command or _default_autostart_command()
                winreg.SetValueEx(key, RUN_VALUE_NAME, 0, winreg.REG_SZ, launch_cmd)
                return True, "Enabled startup with Windows."
            try:
                winreg.DeleteValue(key, RUN_VALUE_NAME)
            except FileNotFoundError:
                pass
            return True, "Disabled startup with Windows."
    except OSError as exc:
        logger.error("Failed to update Windows startup setting: %s", exc)
        return False, f"Could not update Windows startup setting: {exc}"

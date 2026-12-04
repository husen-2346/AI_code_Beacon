"""Antigravity plugin installation, detection, backup, and removal."""

import json
import logging
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger("ai_beacon.plugin")

PLUGIN_DIR_NAME = "ai-agent-beacon"
MANIFEST_FILES = ("plugin.json", "hooks.json")
HELPER_EXE_NAME = "AntigravityBeaconHelper.exe"
HELPER_SCRIPT_REL = "scripts/beacon_hook.py"
HELPER_EXE_REL = f"scripts/{HELPER_EXE_NAME}"


@dataclass(frozen=True)
class PluginStatus:
    """Current installation and health status of the Antigravity plugin."""

    antigravity_detected: bool
    installed: bool
    valid: bool
    install_path: Path
    message: str


def get_antigravity_root(home_dir: Optional[Path] = None) -> Path:
    """Return the user's .gemini directory."""
    base = home_dir if home_dir is not None else Path.home()
    return base / ".gemini"


def get_plugins_dir(home_dir: Optional[Path] = None) -> Path:
    """Return Antigravity's global plugin discovery directory."""
    return get_antigravity_root(home_dir) / "config" / "plugins"


def get_default_source_dir() -> Path:
    """Return the bundled or repository antigravity-plugin directory."""
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidate = Path(meipass) / "antigravity-plugin"
            if candidate.is_dir():
                return candidate
        exe_dir = Path(sys.executable).resolve().parent / "antigravity-plugin"
        if exe_dir.is_dir():
            return exe_dir
    return Path(__file__).resolve().parent.parent.parent / "antigravity-plugin"


def is_antigravity_installed(home_dir: Optional[Path] = None) -> bool:
    """Detect whether Google Antigravity configuration directories exist."""
    root = get_antigravity_root(home_dir)
    return (root / "config").is_dir() or (root / "antigravity").is_dir()


def get_plugin_status(home_dir: Optional[Path] = None) -> PluginStatus:
    """Inspect Antigravity presence and plugin installation integrity."""
    ag_detected = is_antigravity_installed(home_dir)
    install_path = get_plugins_dir(home_dir) / PLUGIN_DIR_NAME

    if not install_path.exists():
        msg = (
            "Antigravity detected, plugin not installed."
            if ag_detected
            else "Antigravity directory not detected."
        )
        return PluginStatus(
            antigravity_detected=ag_detected,
            installed=False,
            valid=False,
            install_path=install_path,
            message=msg,
        )

    missing = [rel for rel in MANIFEST_FILES if not (install_path / rel).is_file()]
    has_helper = (install_path / HELPER_EXE_REL).is_file() or (
        install_path / HELPER_SCRIPT_REL
    ).is_file()
    if not has_helper:
        missing.append(f"{HELPER_EXE_REL} or {HELPER_SCRIPT_REL}")

    if missing:
        return PluginStatus(
            antigravity_detected=ag_detected,
            installed=True,
            valid=False,
            install_path=install_path,
            message=f"Plugin installed but incomplete (missing: {', '.join(missing)}).",
        )

    return PluginStatus(
        antigravity_detected=ag_detected,
        installed=True,
        valid=True,
        install_path=install_path,
        message="Antigravity integration is installed and ready.",
    )


def _create_backup(target_dir: Path, backups_root: Path) -> Optional[Path]:
    """Create a timestamped backup of an existing plugin directory before modifying it."""
    if not target_dir.exists():
        return None
    backups_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_dir = backups_root / f"{PLUGIN_DIR_NAME}_{stamp}"
    shutil.copytree(target_dir, backup_dir)
    logger.info("Created plugin backup at %s", backup_dir)
    return backup_dir


def _rewrite_hooks_command(hooks_path: Path, command: str) -> None:
    """Rewrite hook handler commands inside an installed hooks.json."""
    data = json.loads(hooks_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return
    for group in data.values():
        if not isinstance(group, dict):
            continue
        for event_name, entries in group.items():
            if not isinstance(entries, list):
                continue
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                if "command" in entry:
                    entry["command"] = command
                nested = entry.get("hooks")
                if isinstance(nested, list):
                    for hook in nested:
                        if isinstance(hook, dict) and "command" in hook:
                            hook["command"] = command
    hooks_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def install_plugin(
    source_dir: Optional[Path] = None,
    home_dir: Optional[Path] = None,
) -> tuple[bool, str]:
    """Install or repair the Antigravity plugin with automatic backup of existing files."""
    src = source_dir if source_dir is not None else get_default_source_dir()
    if not src.is_dir():
        return False, f"Plugin source directory not found: {src}"

    for rel in MANIFEST_FILES:
        if not (src / rel).is_file():
            return False, f"Plugin source is missing required file: {rel}"

    helper_exe_src = src / HELPER_EXE_REL
    helper_py_src = src / HELPER_SCRIPT_REL
    if not helper_exe_src.is_file() and not helper_py_src.is_file():
        return False, f"Plugin source is missing helper ({HELPER_EXE_REL} or {HELPER_SCRIPT_REL})."

    plugins_dir = get_plugins_dir(home_dir)
    target_dir = plugins_dir / PLUGIN_DIR_NAME
    if not target_dir.resolve().is_relative_to(plugins_dir.resolve()):
        return False, "Invalid plugin installation path."
    backups_root = plugins_dir / ".backups"

    try:
        plugins_dir.mkdir(parents=True, exist_ok=True)
        if target_dir.exists():
            _create_backup(target_dir, backups_root)
            shutil.rmtree(target_dir)

        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "scripts").mkdir(parents=True, exist_ok=True)

        for filename in ("plugin.json", "hooks.json", "README.md"):
            src_file = src / filename
            if src_file.is_file():
                shutil.copy2(src_file, target_dir / filename)

        if helper_exe_src.is_file():
            shutil.copy2(helper_exe_src, target_dir / HELPER_EXE_REL)
            _rewrite_hooks_command(target_dir / "hooks.json", r"scripts\AntigravityBeaconHelper.exe")
        else:
            shutil.copy2(helper_py_src, target_dir / HELPER_SCRIPT_REL)

        # Validate JSON manifests after copying
        json.loads((target_dir / "plugin.json").read_text(encoding="utf-8"))
        json.loads((target_dir / "hooks.json").read_text(encoding="utf-8"))

        logger.info("Installed Antigravity plugin to %s", target_dir)
        return True, "Antigravity integration installed successfully."
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Failed to install Antigravity plugin: %s", exc)
        return False, f"Failed to install Antigravity integration: {exc}"


def uninstall_plugin(home_dir: Optional[Path] = None) -> tuple[bool, str]:
    """Safely back up and remove the installed Antigravity plugin."""
    plugins_dir = get_plugins_dir(home_dir)
    target_dir = plugins_dir / PLUGIN_DIR_NAME
    backups_root = plugins_dir / ".backups"

    if not target_dir.exists():
        return True, "Antigravity integration is already uninstalled."

    try:
        _create_backup(target_dir, backups_root)
        shutil.rmtree(target_dir)
        logger.info("Uninstalled Antigravity plugin from %s", target_dir)
        return True, "Antigravity integration uninstalled successfully."
    except OSError as exc:
        logger.error("Failed to uninstall Antigravity plugin: %s", exc)
        return False, f"Failed to uninstall Antigravity integration: {exc}"

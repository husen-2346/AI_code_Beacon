"""Automated tests for Phase 5 packaging paths, helper binary, and plugin deployment."""

import json
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import config_manager, plugin_manager

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DIST_DIR = REPO_ROOT / "dist"
HELPER_EXE = DIST_DIR / "AntigravityBeaconHelper.exe"
MAIN_EXE = DIST_DIR / "AI-Agent-Beacon" / "AI-Agent-Beacon.exe"


class TestPackagingCompatibility(unittest.TestCase):
    def test_frozen_autostart_command_uses_exe_only(self) -> None:
        with patch.object(sys, "frozen", True, create=True), patch.object(
            sys, "executable", r"C:\Users\Test\AppData\Local\Programs\AI Agent Beacon\AI-Agent-Beacon.exe"
        ):
            cmd = config_manager._default_autostart_command()
        self.assertEqual(
            cmd,
            r'"C:\Users\Test\AppData\Local\Programs\AI Agent Beacon\AI-Agent-Beacon.exe" --minimized',
        )

    def test_frozen_plugin_source_dir_and_exe_hook_rewrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bundle_dir = tmp_path / "bundle"
            plugin_src = bundle_dir / "antigravity-plugin"
            (plugin_src / "scripts").mkdir(parents=True)
            (plugin_src / "plugin.json").write_text('{"name": "ai-agent-beacon"}', encoding="utf-8")
            (plugin_src / "hooks.json").write_text(
                json.dumps(
                    {
                        "ai-agent-beacon": {
                            "SessionStart": [{"type": "command", "command": "python scripts/beacon_hook.py"}],
                            "PostToolUse": [
                                {
                                    "matcher": "*",
                                    "hooks": [{"type": "command", "command": "python scripts/beacon_hook.py"}],
                                }
                            ],
                        }
                    }
                ),
                encoding="utf-8",
            )
            (plugin_src / "scripts" / "AntigravityBeaconHelper.exe").write_bytes(b"MZ-stub")

            with patch.object(sys, "frozen", True, create=True), patch.object(
                sys, "_MEIPASS", str(bundle_dir), create=True
            ):
                resolved = plugin_manager.get_default_source_dir()
            self.assertEqual(resolved, plugin_src)

            fake_home = tmp_path / "home"
            (fake_home / ".gemini" / "config").mkdir(parents=True)
            ok, msg = plugin_manager.install_plugin(source_dir=plugin_src, home_dir=fake_home)
            self.assertTrue(ok, msg)

            installed_dir = fake_home / ".gemini" / "config" / "plugins" / "ai-agent-beacon"
            self.assertTrue((installed_dir / "scripts" / "AntigravityBeaconHelper.exe").is_file())
            hooks_data = json.loads((installed_dir / "hooks.json").read_text(encoding="utf-8"))
            self.assertEqual(
                hooks_data["ai-agent-beacon"]["SessionStart"][0]["command"],
                r"scripts\AntigravityBeaconHelper.exe",
            )
            self.assertEqual(
                hooks_data["ai-agent-beacon"]["PostToolUse"][0]["hooks"][0]["command"],
                r"scripts\AntigravityBeaconHelper.exe",
            )
            status = plugin_manager.get_plugin_status(home_dir=fake_home)
            self.assertTrue(status.valid)

    @unittest.skipUnless(HELPER_EXE.is_file(), "AntigravityBeaconHelper.exe not built yet")
    def test_packaged_helper_executable_udp_and_malformed_input(self) -> None:
        # 1. Malformed JSON should still output {} and exit 0
        bad_proc = subprocess.run(
            [str(HELPER_EXE)],
            input="{malformed",
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(bad_proc.returncode, 0)
        self.assertEqual(bad_proc.stdout.strip(), "{}")

        # 2. Valid event when UDP receiver is unavailable still exits 0
        no_udp_proc = subprocess.run(
            [str(HELPER_EXE)],
            input=json.dumps({"hookEventName": "SessionStart"}),
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(no_udp_proc.returncode, 0)
        self.assertEqual(no_udp_proc.stdout.strip(), "{}")

        # 3. Valid event when UDP listener is active on 127.0.0.1:5055
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(("127.0.0.1", 5055))
        except OSError:
            sock.close()
            self.skipTest("UDP 127.0.0.1:5055 already in use")
            return

        sock.settimeout(2.0)
        try:
            ok_proc = subprocess.run(
                [str(HELPER_EXE)],
                input=json.dumps({"hookEventName": "PreInvocation"}),
                text=True,
                capture_output=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(ok_proc.returncode, 0)
            self.assertEqual(ok_proc.stdout.strip(), "{}")
            data, _ = sock.recvfrom(1024)
            self.assertEqual(data, b"thinking")
        finally:
            sock.close()

    @unittest.skipUnless(MAIN_EXE.is_file(), "AI-Agent-Beacon.exe not built yet")
    def test_packaged_main_executable_bundle_contains_plugin_resources(self) -> None:
        bundle_root = MAIN_EXE.parent
        internal_plugin = bundle_root / "_internal" / "antigravity-plugin"
        direct_plugin = bundle_root / "antigravity-plugin"
        plugin_dir = internal_plugin if internal_plugin.is_dir() else direct_plugin
        self.assertTrue(plugin_dir.is_dir(), f"Bundled plugin dir missing under {bundle_root}")
        self.assertTrue((plugin_dir / "plugin.json").is_file())
        self.assertTrue((plugin_dir / "hooks.json").is_file())
        self.assertTrue((plugin_dir / "scripts" / "AntigravityBeaconHelper.exe").is_file())


if __name__ == "__main__":
    unittest.main()

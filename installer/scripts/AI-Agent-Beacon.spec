# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

ROOT_DIR = Path(SPECPATH).resolve().parent.parent
DESKTOP_DIR = ROOT_DIR / "desktop"
PLUGIN_DIR = ROOT_DIR / "antigravity-plugin"
HELPER_EXE = ROOT_DIR / "dist" / "AntigravityBeaconHelper.exe"

datas = [
    (str(PLUGIN_DIR / "plugin.json"), "antigravity-plugin"),
    (str(PLUGIN_DIR / "hooks.json"), "antigravity-plugin"),
    (str(PLUGIN_DIR / "README.md"), "antigravity-plugin"),
]

if HELPER_EXE.is_file():
    datas.append((str(HELPER_EXE), "antigravity-plugin/scripts"))
else:
    datas.append((str(PLUGIN_DIR / "scripts" / "beacon_hook.py"), "antigravity-plugin/scripts"))

a = Analysis(
    [str(DESKTOP_DIR / "app" / "main.py")],
    pathex=[str(DESKTOP_DIR)],
    binaries=[],
    datas=datas,
    hiddenimports=["serial.tools.list_ports_windows"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AI-Agent-Beacon",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="AI-Agent-Beacon",
)

# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the public golol Windows build (onedir)."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH)
ASSETS = ROOT / "src" / "riot_login" / "assets"

ctk_datas, ctk_binaries, ctk_hidden = collect_all("customtkinter")

a = Analysis(
    ["src/riot_login/__main__.py"],
    pathex=[str(ROOT / "src")],
    binaries=ctk_binaries,
    datas=[
        *ctk_datas,
        (str(ASSETS / "icon.ico"), "riot_login/assets"),
        (str(ASSETS / "icon.png"), "riot_login/assets"),
    ],
    hiddenimports=[
        *ctk_hidden,
        "uiautomation",
        "keyring.backends.Windows",
        "keyring.backends.fail",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="golol",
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
    uac_admin=False,
    icon=str(ASSETS / "icon.ico") if (ASSETS / "icon.ico").exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="golol",
)

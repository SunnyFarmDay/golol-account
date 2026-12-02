"""Relaunch the process with Administrator rights on Windows."""

from __future__ import annotations

import ctypes
import subprocess
import sys
from pathlib import Path

from riot_login.launch_log import log


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return False


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _dev_python() -> Path:
    python = Path(sys.executable).resolve()
    pythonw = python.with_name("pythonw.exe")
    return pythonw if pythonw.exists() else python


def relaunch_as_admin() -> None:
    """Trigger UAC and exit this process. No-op if already elevated."""
    if sys.platform != "win32":
        return
    if is_admin():
        log("relaunch_as_admin: already admin")
        return

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "SunnyFarmDay.AccountLauncher"
        )
    except Exception:  # noqa: BLE001
        pass

    extras = [arg for arg in sys.argv[1:] if arg not in {"--elevated"}]

    if is_frozen():
        executable = str(Path(sys.executable).resolve())
        params = subprocess.list2cmdline(["--elevated", *extras])
        cwd = str(Path(sys.executable).resolve().parent)
    else:
        executable = str(_dev_python())
        params = subprocess.list2cmdline(["-m", "riot_login", "--elevated", *extras])
        cwd = str(_project_root())

    log(f"relaunch_as_admin: ShellExecute runas exe={executable} params={params}")

    result = int(
        ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            executable,
            params,
            cwd,
            1,
        )
    )
    log(f"relaunch_as_admin: ShellExecute result={result}")
    if result <= 32:
        ctypes.windll.user32.MessageBoxW(
            None,
            "Could not restart as Administrator.\n"
            f"ShellExecute error code: {result}\n\n"
            "Right-click and choose Run as administrator.",
            "Account Launcher",
            0x10,
        )
        raise SystemExit(1)

    raise SystemExit(0)


def ensure_admin_if_enabled(enabled: bool) -> None:
    """Elevate only when the user opted into admin mode."""
    log(f"ensure_admin_if_enabled: enabled={enabled} admin={is_admin()}")
    if not enabled:
        return
    relaunch_as_admin()

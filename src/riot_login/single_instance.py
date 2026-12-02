"""Single-instance helper. Never blocks launch on ghost processes."""

from __future__ import annotations

import os
import sys

import psutil

from riot_login.launch_log import log

try:
    import ctypes
    from ctypes import wintypes
except ImportError:  # pragma: no cover
    ctypes = None  # type: ignore[assignment]


def _is_launcher_process(proc: psutil.Process) -> bool:
    try:
        name = (proc.name() or "").lower()
        cmdline = proc.cmdline() or []
    except (psutil.Error, OSError):
        return False

    if name in {"riot-login.exe", "golol.exe"}:
        return True

    parts = [part.lower() for part in cmdline]
    for index, part in enumerate(parts):
        if part in {"-m", "--module"} and index + 1 < len(parts):
            module = parts[index + 1]
            if module == "riot_login" or module.startswith("riot_login."):
                return True
    return False


def _cmdline(proc: psutil.Process) -> list[str]:
    try:
        return proc.cmdline() or []
    except (psutil.Error, OSError):
        return []


def _pid_has_account_launcher_window(pid: int) -> bool:
    if ctypes is None or sys.platform != "win32":
        return False

    user32 = ctypes.windll.user32
    found = ctypes.c_bool(False)

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def _enum(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        proc_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
        if int(proc_id.value) != pid:
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value or ""
        if title in {"Account Launcher", "Riot Login"}:
            found.value = True
            return False
        return True

    user32.EnumWindows(_enum, 0)
    return bool(found.value)


def find_other_visible_instance_pid() -> int | None:
    current = os.getpid()
    we_are_elevated_child = "--elevated" in sys.argv

    for proc in psutil.process_iter(["pid"]):
        pid = proc.info.get("pid")
        if not pid or pid == current:
            continue
        try:
            if not _is_launcher_process(proc):
                continue
            cmd = _cmdline(proc)
            if we_are_elevated_child and "--elevated" not in cmd:
                continue
            if _pid_has_account_launcher_window(int(pid)):
                return int(pid)
        except (psutil.Error, OSError):
            continue
    return None


def warn_if_already_running() -> None:
    """If another visible UI exists, show a tip but do not exit.

    Exiting here previously left users with no window after UAC.
    """
    other = find_other_visible_instance_pid()
    if other is None:
        log("single_instance: no other visible instance")
        return

    log(f"single_instance: other visible instance pid={other}")
    if sys.platform == "win32" and ctypes is not None:
        ctypes.windll.user32.MessageBoxW(
            None,
            "Another Account Launcher window may already be open.\n"
            f"PID: {other}\n\n"
            "Check the taskbar. This new window will open anyway.",
            "Account Launcher",
            0x40,
        )

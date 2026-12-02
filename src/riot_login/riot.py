from __future__ import annotations

import ctypes
import subprocess
import threading
import time
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

import psutil
import uiautomation as auto


class Cancelled(Exception):
    """Raised when the user cancels an in-progress login flow."""

RIOT_PROCESS_NAMES = {
    "RiotClientServices.exe",
    "RiotClientUx.exe",
    "RiotClientUxRender.exe",
    "Riot Client.exe",
    "LeagueClient.exe",
    "LeagueClientUx.exe",
    "LeagueClientUxRender.exe",
}

# Main UI process only (skip gpu/renderer/utility children).
MAIN_UI_PROCESS_NAMES = {"riot client.exe", "riotclientux.exe"}

SEARCH_DEPTH = 64
WM_GETOBJECT = 0x003D
OBJID_CLIENT = 0xFFFFFFFC

user32 = ctypes.windll.user32
StatusCallback = Callable[[str], None]
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)


def _log(status: StatusCallback | None, message: str) -> None:
    if status:
        status(message)


def _check_cancel(cancel: threading.Event | None) -> None:
    if cancel is not None and cancel.is_set():
        raise Cancelled("Cancelled")


def _sleep(seconds: float, cancel: threading.Event | None = None) -> None:
    """Sleep in short slices so Cancel stays responsive."""
    deadline = time.monotonic() + seconds
    while True:
        _check_cancel(cancel)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        time.sleep(min(0.1, remaining))


def kill_riot_processes(
    status: StatusCallback | None = None,
    cancel: threading.Event | None = None,
) -> int:
    killed = 0
    for proc in psutil.process_iter(["pid", "name"]):
        _check_cancel(cancel)
        name = proc.info.get("name") or ""
        if name not in RIOT_PROCESS_NAMES:
            continue
        try:
            _log(status, f"Stopping {name} (pid {proc.pid})")
            proc.kill()
            proc.wait(timeout=10)
            killed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired) as exc:
            _log(status, f"Could not stop {name}: {exc}")
    if killed == 0:
        _log(status, "No Riot/League processes were running")
    else:
        _log(status, f"Stopped {killed} process(es)")
        _sleep(1.0, cancel)
    return killed


def launch_riot_client(
    exe_path: str,
    args: list[str],
    status: StatusCallback | None = None,
    cancel: threading.Event | None = None,
) -> None:
    _check_cancel(cancel)
    path = Path(exe_path)
    if not path.is_file():
        raise FileNotFoundError(f"Riot Client not found: {exe_path}")

    command = [str(path), *args]
    _log(status, f"Launching: {' '.join(command)}")
    subprocess.Popen(
        command,
        cwd=str(path.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _is_helper_process(proc: psutil.Process) -> bool:
    try:
        cmdline = proc.cmdline()
    except (psutil.Error, OSError):
        return False
    return any(arg.startswith("--type=") for arg in cmdline)


def riot_main_pids() -> set[int]:
    pids: set[int] = set()
    for proc in psutil.process_iter(["pid", "name"]):
        name = (proc.info.get("name") or "").lower()
        if name not in MAIN_UI_PROCESS_NAMES:
            continue
        try:
            if _is_helper_process(proc):
                continue
        except (psutil.Error, OSError):
            continue
        pids.add(int(proc.info["pid"]))
    return pids


def _enum_hwnds_for_pids(pids: set[int]) -> list[int]:
    if not pids:
        return []

    found: list[int] = []

    @WNDENUMPROC
    def _callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids:
            # Skip tiny/tool windows; login UI is a normal overlapped window.
            rect = wintypes.RECT()
            if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                width = rect.right - rect.left
                height = rect.bottom - rect.top
                if width >= 400 and height >= 400:
                    found.append(int(hwnd))
        return True

    user32.EnumWindows(_callback, 0)
    return found


def _force_accessibility(hwnd: int, window: auto.Control | None = None) -> None:
    user32.SendMessageW(hwnd, WM_GETOBJECT, 0, OBJID_CLIENT)
    if window is None:
        return
    legacy = window.PaneControl(Name="Chrome Legacy Window", searchDepth=SEARCH_DEPTH)
    if legacy.Exists(0.15, 0.05):
        legacy_hwnd = int(legacy.NativeWindowHandle or 0)
        if legacy_hwnd:
            user32.SendMessageW(legacy_hwnd, WM_GETOBJECT, 0, OBJID_CLIENT)


def _bring_hwnd_to_front(hwnd: int) -> None:
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    # Alt key trick helps SetForegroundWindow succeed more often.
    user32.keybd_event(0x12, 0, 0, 0)  # VK_MENU down
    user32.keybd_event(0x12, 0, 2, 0)  # VK_MENU up
    user32.SetForegroundWindow(hwnd)


def _get_edit_value(edit: auto.Control) -> str:
    try:
        return edit.GetValuePattern().Value or ""
    except Exception:  # noqa: BLE001
        return ""


def _set_edit_value(edit: auto.Control, text: str, *, masked: bool = False) -> None:
    """Set a field in one shot via ValuePattern (no slow key-by-key typing)."""
    edit.GetValuePattern().SetValue(text)
    current = _get_edit_value(edit)
    if masked:
        return
    if current == text:
        return

    # Rare fallback if SetValue didn't stick.
    edit.SetFocus()
    edit.SendKeys("{Ctrl}a")
    auto.SendKeys(text, waitTime=0)
    if _get_edit_value(edit) != text:
        raise RuntimeError("Could not fill a Riot Client login field")


def _extract_login_fields(window: auto.Control) -> tuple[auto.Control, auto.Control] | None:
    username = window.EditControl(AutomationId="username", searchDepth=SEARCH_DEPTH)
    password = window.EditControl(AutomationId="password", searchDepth=SEARCH_DEPTH)
    if username.Exists(0.05, 0.02) and password.Exists(0.05, 0.02):
        return username, password

    username = window.EditControl(Name="USERNAME", searchDepth=SEARCH_DEPTH)
    password = window.EditControl(Name="PASSWORD", searchDepth=SEARCH_DEPTH)
    if username.Exists(0.05, 0.02) and password.Exists(0.05, 0.02):
        return username, password
    return None


def find_login_form(
    status: StatusCallback | None = None,
    *,
    focus: bool = False,
) -> tuple[int, auto.Control, auto.Control, auto.Control] | None:
    """Return (hwnd, window, username, password) if the login form is ready."""
    pids = riot_main_pids()
    if not pids:
        return None

    for hwnd in _enum_hwnds_for_pids(pids):
        try:
            if focus:
                _bring_hwnd_to_front(hwnd)
            _force_accessibility(hwnd)
            window = auto.ControlFromHandle(hwnd)
            if window is None:
                continue
            _force_accessibility(hwnd, window)
            fields = _extract_login_fields(window)
            if fields is None:
                continue
            username, password = fields
            _log(status, f"Login form ready (hwnd={hwnd}, pid={list(pids)[0]})")
            return hwnd, window, username, password
        except Exception:  # noqa: BLE001
            continue
    return None


def wait_for_login_form(
    timeout_seconds: float = 120.0,
    status: StatusCallback | None = None,
    cancel: threading.Event | None = None,
) -> tuple[int, auto.Control, auto.Control, auto.Control]:
    _log(status, "Waiting for Riot login form...")
    deadline = time.monotonic() + timeout_seconds
    last_note = 0.0
    while time.monotonic() < deadline:
        _check_cancel(cancel)
        ready = find_login_form(status=None, focus=False)
        if ready is not None:
            _log(status, "Login form ready")
            return ready

        now = time.monotonic()
        if now - last_note > 2.5:
            pids = riot_main_pids()
            hwnds = _enum_hwnds_for_pids(pids)
            _log(
                status,
                f"Still waiting… ui_pids={sorted(pids) or '-'} windows={len(hwnds)}",
            )
            last_note = now
        _sleep(0.2, cancel)

    raise TimeoutError("Timed out waiting for Riot login form")


def _iter_riot_windows() -> list[tuple[int, auto.Control]]:
    windows: list[tuple[int, auto.Control]] = []
    for hwnd in _enum_hwnds_for_pids(riot_main_pids()):
        try:
            _force_accessibility(hwnd)
            window = auto.ControlFromHandle(hwnd)
            if window is not None:
                windows.append((hwnd, window))
        except Exception:  # noqa: BLE001
            continue
    return windows


def _collect_play_buttons(window: auto.Control) -> list[auto.Control]:
    buttons: list[auto.Control] = []
    stack = list(window.GetChildren())
    while stack:
        node = stack.pop()
        try:
            stack.extend(node.GetChildren())
        except Exception:  # noqa: BLE001
            continue
        if node.ControlTypeName != "ButtonControl":
            continue
        if (node.Name or "").strip() != "Play":
            continue
        buttons.append(node)
    return buttons


def _play_button_score(button: auto.Control) -> tuple[int, int, int]:
    """Prefer on-screen, enabled, lower-on-page CTA buttons."""
    rect = button.BoundingRectangle
    height = max(0, int(rect.bottom - rect.top))
    width = max(0, int(rect.right - rect.left))
    on_screen = 0 if button.IsOffscreen else 1
    enabled = 1 if button.IsEnabled else 0
    # Larger + lower (typical main Play CTA) wins.
    return (on_screen, enabled, height * width + int(rect.bottom))


def find_play_button(
    status: StatusCallback | None = None,
) -> tuple[int, auto.Control] | None:
    """Return (hwnd, visible Play CTA). Ignores off-screen duplicates."""
    best: tuple[int, auto.Control, tuple[int, int, int]] | None = None

    for hwnd, window in _iter_riot_windows():
        try:
            _force_accessibility(hwnd, window)
            for button in _collect_play_buttons(window):
                if button.IsOffscreen:
                    continue
                score = _play_button_score(button)
                if best is None or score > best[2]:
                    best = (hwnd, button, score)
        except Exception:  # noqa: BLE001
            continue

    if best is None:
        return None
    hwnd, button, _score = best
    _log(status, f"Play button ready (hwnd={hwnd})")
    return hwnd, button


def wait_for_play_button(
    timeout_seconds: float = 180.0,
    status: StatusCallback | None = None,
    cancel: threading.Event | None = None,
) -> tuple[int, auto.Control]:
    _log(status, "Waiting for Play button...")
    deadline = time.monotonic() + timeout_seconds
    last_note = 0.0
    while time.monotonic() < deadline:
        _check_cancel(cancel)
        ready = find_play_button(status=None)
        if ready is not None:
            _log(status, "Play button ready")
            return ready

        now = time.monotonic()
        if now - last_note > 2.5:
            _log(status, "Still waiting for Play…")
            last_note = now
        _sleep(0.4, cancel)

    raise TimeoutError("Timed out waiting for the Play button")


def _league_client_running() -> bool:
    for proc in psutil.process_iter(["name"]):
        name = (proc.info.get("name") or "").lower()
        if name in {"leagueclient.exe", "leagueclientux.exe"}:
            return True
    return False


def click_play_button(
    status: StatusCallback | None = None,
    cancel: threading.Event | None = None,
) -> None:
    hwnd, button = wait_for_play_button(status=status, cancel=cancel)
    _check_cancel(cancel)
    _bring_hwnd_to_front(hwnd)
    ready = find_play_button(status=None)
    if ready is not None:
        hwnd, button = ready
        _bring_hwnd_to_front(hwnd)

    rect = button.BoundingRectangle
    _log(
        status,
        f"Clicking Play at ({rect.left},{rect.top})-({rect.right},{rect.bottom})",
    )

    # Prefer a real mouse click. Invoke() often throws COM noise after Chromium
    # tears down the button mid-navigation, even when Play already worked.
    try:
        button.Click(simulateMove=False)
    except Exception as exc:  # noqa: BLE001
        # -2147220991: event unable to invoke subscribers (button gone after click)
        message = str(exc)
        if "-2147220991" not in message and "unable to invoke" not in message.lower():
            raise
        _log(status, "Play click COM warning ignored (button likely already activated)")

    # Confirm success: Play disappears/disables or League starts.
    deadline = time.monotonic() + 20.0
    while time.monotonic() < deadline:
        _check_cancel(cancel)
        if _league_client_running():
            _log(status, "League client starting")
            return
        still = find_play_button(status=None)
        if still is None:
            _log(status, "Play clicked")
            return
        _, remaining = still
        if remaining.IsOffscreen or not remaining.IsEnabled:
            _log(status, "Play clicked")
            return
        _sleep(0.4, cancel)

    _log(status, "Play clicked")


def login_with_ui(
    username: str,
    password: str,
    status: StatusCallback | None = None,
    cancel: threading.Event | None = None,
) -> None:
    with auto.UIAutomationInitializerInThread():
        hwnd, _window, user_edit, pass_edit = wait_for_login_form(
            status=status, cancel=cancel
        )
        _check_cancel(cancel)
        _bring_hwnd_to_front(hwnd)
        _force_accessibility(hwnd)

        _log(status, f"Filling login for {username}")
        _set_edit_value(user_edit, username)
        _set_edit_value(pass_edit, password, masked=True)
        pass_edit.SetFocus()
        auto.SendKeys("{ENTER}", waitTime=0)
        _log(
            status,
            "Credentials submitted — finish captcha/2FA in the client if prompted",
        )
        click_play_button(status=status, cancel=cancel)


def run_login_flow(
    *,
    exe_path: str,
    args: list[str],
    username: str,
    password: str,
    status: StatusCallback | None = None,
    cancel: threading.Event | None = None,
) -> None:
    # Always full restart so a different profile never reuses the previous session.
    _log(status, "Starting…")
    kill_riot_processes(status=status, cancel=cancel)
    _sleep(0.4, cancel)
    launch_riot_client(exe_path, args, status=status, cancel=cancel)
    _sleep(1.0, cancel)
    login_with_ui(username, password, status=status, cancel=cancel)

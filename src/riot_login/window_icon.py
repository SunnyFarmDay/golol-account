"""Force a proper Windows taskbar icon (Tk alone often keeps the Python icon)."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

import customtkinter as ctk


def _assets_dir() -> Path:
    # PyInstaller extracts datas into sys._MEIPASS.
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "riot_login" / "assets"
        if bundled.is_dir():
            return bundled
        alt = Path(meipass) / "assets"
        if alt.is_dir():
            return alt
    return Path(__file__).resolve().parent / "assets"


ASSETS_DIR = _assets_dir()
ICON_ICO = ASSETS_DIR / "icon.ico"
ICON_PNG = ASSETS_DIR / "icon.png"

APP_USER_MODEL_ID = "SunnyFarmDay.AccountLauncher"

# Win32
WM_SETICON = 0x0080
ICON_SMALL = 0
ICON_BIG = 1
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x0010
LR_DEFAULTSIZE = 0x0040


def _set_app_user_model_id() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:  # noqa: BLE001
        pass


def _load_icon_handle(path: Path, *, small: bool) -> int:
    user32 = ctypes.windll.user32
    size = 16 if small else 32
    handle = user32.LoadImageW(
        None,
        str(path),
        IMAGE_ICON,
        size,
        size,
        LR_LOADFROMFILE,
    )
    return int(handle or 0)


def apply_window_icon(window: ctk.CTk) -> None:
    """Apply icon to title bar + taskbar on Windows."""
    _set_app_user_model_id()

    try:
        if ICON_ICO.exists():
            window.iconbitmap(default=str(ICON_ICO))
    except Exception:  # noqa: BLE001
        pass

    try:
        if ICON_PNG.exists():
            from PIL import Image, ImageTk

            image = Image.open(ICON_PNG).resize((64, 64), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image)
            window.iconphoto(True, photo)
            window._app_icon_photo = photo
    except Exception:  # noqa: BLE001
        pass

    if sys.platform != "win32" or not ICON_ICO.exists():
        return

    def _apply_win32() -> None:
        try:
            hwnd = int(window.winfo_id())
            # On Tk, winfo_id is often a child HWND; climb to the toplevel frame.
            user32 = ctypes.windll.user32
            root = user32.GetAncestor(hwnd, 2)  # GA_ROOT = 2
            if root:
                hwnd = int(root)

            small = _load_icon_handle(ICON_ICO, small=True)
            big = _load_icon_handle(ICON_ICO, small=False)
            if small:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small)
            if big:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big)
            window._win32_icon_handles = (small, big)
        except Exception:  # noqa: BLE001
            pass

    # Window must exist before WM_SETICON sticks for the taskbar.
    window.after(50, _apply_win32)
    window.after(400, _apply_win32)

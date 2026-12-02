"""Find which Riot window actually owns the login fields."""

from __future__ import annotations

import ctypes
import time

import psutil
import uiautomation as auto

from riot_login.riot import _force_chromium_accessibility, _is_riot_process

WM_GETOBJECT = 0x003D
OBJID_CLIENT = 0xFFFFFFFC


def main() -> None:
    with auto.UIAutomationInitializerInThread():
        for window in auto.GetRootControl().GetChildren():
            try:
                if window.ControlTypeName != "WindowControl":
                    continue
                proc = psutil.Process(window.ProcessId).name()
            except Exception:
                continue
            title = window.Name or ""
            if not (_is_riot_process(proc) or title.startswith("Riot")):
                continue

            hwnd = int(window.NativeWindowHandle or 0)
            if hwnd:
                ctypes.windll.user32.SendMessageW(hwnd, WM_GETOBJECT, 0, OBJID_CLIENT)
            window.SetActive(waitTime=0.1)
            _force_chromium_accessibility(window)
            time.sleep(0.3)

            user = window.EditControl(AutomationId="username", searchDepth=64)
            password = window.EditControl(AutomationId="password", searchDepth=64)
            root = window.Control(AutomationId="RootWebArea", searchDepth=64)
            print(
                f"pid={window.ProcessId} proc={proc!r} title={title!r} "
                f"class={window.ClassName!r} "
                f"root={root.Exists(0, 0)} "
                f"user={user.Exists(0, 0)} pass={password.Exists(0, 0)} "
                f"offscreen={window.IsOffscreen} minimize={window.IsMinimize}"
            )


if __name__ == "__main__":
    main()

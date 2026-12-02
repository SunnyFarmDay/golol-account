"""List top-level windows to debug Riot Client title/process matching."""

from __future__ import annotations

import psutil
import uiautomation as auto


def main() -> None:
    with auto.UIAutomationInitializerInThread():
        for window in auto.GetRootControl().GetChildren():
            try:
                if window.ControlTypeName != "WindowControl":
                    continue
                title = window.Name or ""
                pid = window.ProcessId
                try:
                    proc = psutil.Process(pid).name()
                except psutil.Error:
                    proc = "?"
                interesting = any(
                    key in (title + " " + proc).lower()
                    for key in ("riot", "league", "chrome", "electron")
                )
                if interesting or "Riot" in title:
                    print(f"pid={pid} proc={proc!r} title={title!r}")
            except Exception as exc:  # noqa: BLE001
                print(f"scan error: {exc}")


if __name__ == "__main__":
    main()

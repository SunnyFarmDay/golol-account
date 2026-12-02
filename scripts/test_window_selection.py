"""Ensure we select Riot Client.exe, not this app's window."""

from __future__ import annotations

import threading
import traceback

import uiautomation as auto

from riot_login.riot import _find_login_fields, _find_riot_window, _process_name


def main() -> None:
    logs: list[str] = []
    errors: list[str] = []

    def worker() -> None:
        try:
            with auto.UIAutomationInitializerInThread():
                window = _find_riot_window()
                if window is None:
                    raise RuntimeError("no window")
                proc = _process_name(window.ProcessId)
                logs.append(
                    f"selected title={window.Name!r} class={window.ClassName!r} proc={proc!r}"
                )
                if proc.replace(" ", "") not in {
                    "riotclient.exe",
                    "riotclientux.exe",
                } and "riotclient" not in proc.replace(" ", ""):
                    raise RuntimeError(f"selected wrong process: {proc!r}")
                if window.Name == "Riot Login" or window.ClassName == "TkTopLevel":
                    raise RuntimeError("selected our app window")
                user, password = _find_login_fields(window, timeout_seconds=15, status=logs.append)
                logs.append(f"fields ok user={user.AutomationId} pass={password.AutomationId}")
        except Exception:  # noqa: BLE001
            errors.append(traceback.format_exc())

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join(40)
    print("LOGS:")
    for line in logs:
        print(f"  {line}")
    if errors:
        print(errors[0])
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    main()
